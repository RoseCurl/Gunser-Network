package keeper_test

import (
	"context"
	"testing"
	"time"

	corestore "cosmossdk.io/core/store"
	"github.com/cosmos/cosmos-sdk/codec"
	"github.com/cosmos/cosmos-sdk/runtime"
	storetypes "github.com/cosmos/cosmos-sdk/store/v2/types"
	"github.com/cosmos/cosmos-sdk/testutil"
	sdk "github.com/cosmos/cosmos-sdk/types"
	moduletestutil "github.com/cosmos/cosmos-sdk/types/module/testutil"
	authtypes "github.com/cosmos/cosmos-sdk/x/auth/types"
	module "gsrchain/x/gsr/module"

	"gsrchain/x/gsr/keeper"
	"gsrchain/x/gsr/types"
)

var testCtx sdk.Context
var testKey = storetypes.NewKVStoreKey(types.StoreKey)

func testStore(t *testing.T) corestore.KVStoreService {
	testCtx = testutil.DefaultContextWithDB(t, testKey, storetypes.NewTransientStoreKey("t")).Ctx
	return runtime.NewKVStoreService(testKey)
}

func testCodec() codec.Codec { return moduletestutil.MakeTestEncodingConfig(module.AppModule{}).Codec }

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
