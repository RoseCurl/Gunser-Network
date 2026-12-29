package keeper

import (
	"context"

	"gsrchain/x/gsr/types"

	errorsmod "cosmossdk.io/errors"
)

func (k msgServer) ValidateReferral(ctx context.Context, msg *types.MsgValidateReferral) (*types.MsgValidateReferralResponse, error) {
	if _, err := k.addressCodec.StringToBytes(msg.Creator); err != nil {
		return nil, errorsmod.Wrap(err, "invalid authority address")
	}

	// TODO: Handle the message

	return &types.MsgValidateReferralResponse{}, nil
}
