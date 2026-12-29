package keeper

import (
	"context"

	"gsrchain/x/gsr/types"
)

func (k msgServer) ValidateReferral(ctx context.Context, msg *types.MsgValidateReferral) (*types.MsgValidateReferralResponse, error) {
	if err := k.validate(ctx, msg.Creator, msg.Referee); err != nil {
		return nil, err
	}
	return &types.MsgValidateReferralResponse{}, nil
}
