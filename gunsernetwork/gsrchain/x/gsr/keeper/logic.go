package keeper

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
