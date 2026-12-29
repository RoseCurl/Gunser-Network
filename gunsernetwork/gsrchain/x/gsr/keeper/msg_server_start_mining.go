package keeper

import (
	"context"

	"gsrchain/x/gsr/types"
)

func (k msgServer) StartMining(ctx context.Context, msg *types.MsgStartMining) (*types.MsgStartMiningResponse, error) {
	if err := k.start(ctx, msg.Creator); err != nil {
		return nil, err
	}
	return &types.MsgStartMiningResponse{}, nil
}
