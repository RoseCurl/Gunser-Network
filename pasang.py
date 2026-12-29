#!/usr/bin/env python3
# Jalankan dari root repo: python3 gunsernetwork-atau-root/pasang.py
import hashlib, os, pathlib, re, subprocess, sys

ROOT = pathlib.Path("gunsernetwork/gsrchain")
if not ROOT.is_dir(): sys.exit("Jalankan dari folder Gunser-Network")
os.chdir(ROOT)

def put(path, text): pathlib.Path(path).write_text(text)
def edit(path, old, new):
    s = pathlib.Path(path).read_text()
    if new in s: return
    if old not in s: sys.exit(f"Pola tidak ditemukan di {path}: {old}")
    put(path, s.replace(old, new, 1))

def bech32(hrp, data):
    cs = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
    def polymod(v):
        c = 1
        for x in v:
            t = c >> 25; c = (c & 0x1ffffff) << 5 ^ x
            for i, g in enumerate((0x3b6a57b2,0x26508e6d,0x1ea119fa,0x3d4233dd,0x2a1462b3)):
                if t >> i & 1: c ^= g
        return c
    bits = "".join(f"{b:08b}" for b in data); bits += "0" * (-len(bits) % 5)
    d = [int(bits[i:i+5], 2) for i in range(0, len(bits), 5)]
    exp = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]
    m = polymod(exp + d + [0]*6) ^ 1
    return hrp + "1" + "".join(cs[x] for x in d + [m >> 5*(5-i) & 31 for i in range(6)])

POOL = bech32("gsr", hashlib.sha256(b"gsr_pool").digest()[:20])

k = "x/gsr/keeper/"
edit(k+"keeper.go", "Params collections.Item[types.Params]\n",
     "Params collections.Item[types.Params]\n\tAccounts collections.Map[string, string]\n")
edit(k+"keeper.go", '"params", codec.CollValue[types.Params](cdc)),\n',
     '"params", codec.CollValue[types.Params](cdc)),\n\t\tAccounts: collections.NewMap(sb, collections.NewPrefix("a_gsr"), "accounts", collections.StringKey, collections.StringValue),\n')
edit("x/gsr/types/expected_keepers.go", "// Methods imported from bank should be defined here\n",
     "// Methods imported from bank should be defined here\n\tSendCoins(context.Context, sdk.AccAddress, sdk.AccAddress, sdk.Coins) error\n")

# modul gsr tidak boleh punya izin mint
p = pathlib.Path("app/app_config.go")
p.write_text(re.sub(r"(Account: gsrmoduletypes\.ModuleName), Permissions: \[\]string\{[^}]*\}", r"\1", p.read_text()))

put(k+"logic.go", r'''package keeper

import (
	"context"
	"encoding/json"
	"errors"

	"cosmossdk.io/collections"
	errorsmod "cosmossdk.io/errors"
	"cosmossdk.io/math"
	sdk "github.com/cosmos/cosmos-sdk/types"
	sdkerrors "github.com/cosmos/cosmos-sdk/types/errors"
	authtypes "github.com/cosmos/cosmos-sdk/x/auth/types"

	"gsrchain/x/gsr/types"
)

const (
	unit        uint64 = 1_000_000
	poolInitial        = 6_000_000 * unit
	session     int64  = 86400
	maxRefs     uint64 = 20
)

type account struct {
	Start    int64
	Pending  uint64
	Refs     uint64
	Referrer string
	Claimed  bool
	Valid    bool
}

func reject(msg string) error { return errorsmod.Wrap(sdkerrors.ErrInvalidRequest, msg) }

func (k Keeper) load(ctx context.Context, addr string) (a account, err error) {
	if _, err = k.addressCodec.StringToBytes(addr); err != nil {
		return a, errorsmod.Wrap(sdkerrors.ErrInvalidAddress, addr)
	}
	raw, err := k.Accounts.Get(ctx, addr)
	if errors.Is(err, collections.ErrNotFound) {
		return a, nil
	}
	if err != nil {
		return a, err
	}
	return a, json.Unmarshal([]byte(raw), &a)
}

func (k Keeper) save(ctx context.Context, addr string, a account) error {
	raw, err := json.Marshal(a)
	if err != nil {
		return err
	}
	return k.Accounts.Set(ctx, addr, string(raw))
}

// pay mengirim dari pool. Reward dibagi dua tiap sisa pool berkurang setengah.
func (k Keeper) pay(ctx context.Context, to string, amt uint64) error {
	pool := authtypes.NewModuleAddress("gsr_pool")
	left := k.bankKeeper.SpendableCoins(ctx, pool).AmountOf("ugsr").Uint64()
	for th := poolInitial / 2; th > 0 && left <= th; th /= 2 {
		amt /= 2
	}
	amt = min(amt, left)
	if amt == 0 {
		return nil
	}
	dst, err := k.addressCodec.StringToBytes(to)
	if err != nil {
		return err
	}
	return k.bankKeeper.SendCoins(ctx, pool, dst, sdk.NewCoins(sdk.NewCoin("ugsr", math.NewIntFromUint64(amt))))
}

func (k Keeper) register(ctx context.Context, user, referrer string) error {
	u, err := k.load(ctx, user)
	if err != nil {
		return err
	}
	r, err := k.load(ctx, referrer)
	if err != nil {
		return err
	}
	if user == referrer || u.Referrer != "" || u.Start != 0 || u.Claimed || r.Referrer == user {
		return reject("referral ditolak")
	}
	u.Referrer = referrer
	return k.save(ctx, user, u)
}

func (k Keeper) start(ctx context.Context, user string) error {
	u, err := k.load(ctx, user)
	if err != nil {
		return err
	}
	if u.Start != 0 {
		return reject("sesi masih aktif atau belum di-claim")
	}
	u.Start = sdk.UnwrapSDKContext(ctx).BlockTime().Unix()
	u.Pending = unit + unit/2*min(u.Refs, maxRefs)
	return k.save(ctx, user, u)
}

func (k Keeper) claim(ctx context.Context, user string) error {
	u, err := k.load(ctx, user)
	if err != nil {
		return err
	}
	if u.Start == 0 || sdk.UnwrapSDKContext(ctx).BlockTime().Unix()-u.Start < session {
		return reject("belum bisa claim")
	}
	if err := k.pay(ctx, user, u.Pending); err != nil {
		return err
	}
	u.Start, u.Claimed = 0, true
	return k.save(ctx, user, u)
}

func (k Keeper) validate(ctx context.Context, sender, referee string) error {
	u, err := k.load(ctx, referee)
	if err != nil {
		return err
	}
	if sender != types.Attestor || u.Referrer == "" || !u.Claimed || u.Valid {
		return reject("validasi ditolak")
	}
	r, err := k.load(ctx, u.Referrer)
	if err != nil {
		return err
	}
	u.Valid = true
	r.Refs++
	if err := k.save(ctx, referee, u); err != nil {
		return err
	}
	if err := k.save(ctx, u.Referrer, r); err != nil {
		return err
	}
	return k.pay(ctx, u.Referrer, unit*3/2)
}
''')

for name, file, call in [
    ("Register","register","k.register(ctx, msg.Creator, msg.Referrer)"),
    ("StartMining","start_mining","k.start(ctx, msg.Creator)"),
    ("ClaimReward","claim_reward","k.claim(ctx, msg.Creator)"),
    ("ValidateReferral","validate_referral","k.validate(ctx, msg.Creator, msg.Referee)")]:
    put(f"{k}msg_server_{file}.go", f'''package keeper

import (
	"context"

	"gsrchain/x/gsr/types"
)

func (k msgServer) {name}(ctx context.Context, msg *types.Msg{name}) (*types.Msg{name}Response, error) {{
	if err := {call}; err != nil {{
		return nil, err
	}}
	return &types.Msg{name}Response{{}}, nil
}}
''')

# kunci attestor disimpan di luar repo
home = os.path.expanduser("~/.gsr-keys")
base = ["go","run","./cmd/gsrchaind","keys"]
opt = ["--keyring-backend","test","--home",home]
show = lambda: subprocess.run(base+["show","attestor","-a"]+opt, capture_output=True, text=True)
pathlib.Path("x/gsr/types/attestor.go").write_text('package types\n\n// Attestor memvalidasi referral.\nvar Attestor = ""\n')
if show().returncode:
    subprocess.run(base+["add","attestor"]+opt, check=True, capture_output=True)
att = show().stdout.strip()
if not att.startswith("gsr1"): sys.exit("Gagal membuat attestor: " + show().stderr)
put("x/gsr/types/attestor.go", f'package types\n\n// Attestor memvalidasi referral.\nvar Attestor = "{att}"\n')

G = 1_000_000
acc = lambda n, a, addr="": f'- name: {n}\n' + (f'  address: {addr}\n' if addr else "") + f'  coins:\n  - {a}ugsr\n'
put("config.yml", "version: 1\nvalidation: sovereign\ndefault_denom: ugsr\naccounts:\n"
    + acc("community", 6000000*G, POOL) + acc("ecosystem", 1500000*G) + acc("treasury", 999999*G)
    + acc("attestor", G, att) + acc("liquidity", 800000*G) + acc("validators", 500000*G) + acc("security", 200000*G)
    + f'''client:
  openapi:
    path: docs/static/openapi.json
validators:
- name: validators
  bonded: {100000*G}ugsr
genesis:
  chain_id: gunser-testnet-1
  app_state:
    mint:
      minter:
        inflation: "0.000000000000000000"
      params:
        mint_denom: ugsr
        inflation_rate_change: "0.000000000000000000"
        inflation_max: "0.000000000000000000"
        inflation_min: "0.000000000000000000"
''')

put(k+"logic_test.go", r'''package keeper_test

import (
	"context"
	"testing"
	"time"

	sdk "github.com/cosmos/cosmos-sdk/types"
	authtypes "github.com/cosmos/cosmos-sdk/x/auth/types"

	"gsrchain/x/gsr/keeper"
	"gsrchain/x/gsr/types"
)

type bank map[string]sdk.Coins

func (b bank) SpendableCoins(_ context.Context, a sdk.AccAddress) sdk.Coins { return b[string(a)] }
func (b bank) SendCoins(_ context.Context, f, t sdk.AccAddress, c sdk.Coins) error {
	b[string(f)] = b[string(f)].Sub(c...)
	b[string(t)] = b[string(t)].Add(c...)
	return nil
}

func TestMining(t *testing.T) {
	f := initFixture(t)
	pool := string(authtypes.NewModuleAddress("gsr_pool"))
	b := bank{pool: sdk.NewCoins(sdk.NewInt64Coin("ugsr", 6_000_000_000_000))}
	k := f.keeper
	nk := keeper.NewKeeper(testStore(t), testCodec(), f.addressCodec, k.GetAuthority(), b)
	srv := keeper.NewMsgServerImpl(nk)
	ctx := testCtx.WithBlockTime(time.Unix(1000, 0))
	raw := []byte("aaaaaaaaaaaaaaaaaaaa")
	a, _ := f.addressCodec.BytesToString(raw)
	if _, err := srv.StartMining(ctx, &types.MsgStartMining{Creator: a}); err != nil {
		t.Fatal(err)
	}
	claim := &types.MsgClaimReward{Creator: a}
	if _, err := srv.ClaimReward(ctx, claim); err == nil {
		t.Fatal("claim terlalu cepat")
	}
	later := ctx.WithBlockTime(time.Unix(1000+86400, 0))
	if _, err := srv.ClaimReward(later, claim); err != nil {
		t.Fatal(err)
	}
	if _, err := srv.ClaimReward(later, claim); err == nil {
		t.Fatal("claim ganda")
	}
	if got := b[string(raw)].AmountOf("ugsr").Int64(); got != 1_000_000 {
		t.Fatal(got)
	}
}
''')
# helper tes: store baru dengan context yang sama
edit(k+"logic_test.go", "type bank map", r'''var testCtx sdk.Context
var testKey = storetypes.NewKVStoreKey(types.StoreKey)

func testStore(t *testing.T) corestore.KVStoreService {
	testCtx = testutil.DefaultContextWithDB(t, testKey, storetypes.NewTransientStoreKey("t")).Ctx
	return runtime.NewKVStoreService(testKey)
}

func testCodec() codec.Codec { return moduletestutil.MakeTestEncodingConfig(module.AppModule{}).Codec }

type bank map''')
edit(k+"logic_test.go", '"time"\n\n', '''"time"

	corestore "cosmossdk.io/core/store"
	"github.com/cosmos/cosmos-sdk/codec"
	"github.com/cosmos/cosmos-sdk/runtime"
	storetypes "github.com/cosmos/cosmos-sdk/store/v2/types"
	"github.com/cosmos/cosmos-sdk/testutil"
	moduletestutil "github.com/cosmos/cosmos-sdk/types/module/testutil"
	module "gsrchain/x/gsr/module"
''')

subprocess.run("gofmt -w x/gsr", shell=True)
if subprocess.run("go build ./...", shell=True).returncode: sys.exit("BUILD GAGAL")
print("BUILD OK")
sys.exit("TES GAGAL" if subprocess.run("go test ./x/gsr/keeper/", shell=True).returncode else print("TES OK"))
