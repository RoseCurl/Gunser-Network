package keeper

import (
	"context"

	"gsrchain/x/gsr/types"
)

func (k msgServer) ClaimReward(ctx context.Context, msg *types.MsgClaimReward) (*types.MsgClaimRewardResponse, error) {
	if err := k.claim(ctx, msg.Creator); err != nil {
		return nil, err
	}
	return &types.MsgClaimRewardResponse{}, nil
}
