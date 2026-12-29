package keeper

import (
	"context"

	"gsrchain/x/gsr/types"

	errorsmod "cosmossdk.io/errors"
)

func (k msgServer) Register(ctx context.Context, msg *types.MsgRegister) (*types.MsgRegisterResponse, error) {
	if _, err := k.addressCodec.StringToBytes(msg.Creator); err != nil {
		return nil, errorsmod.Wrap(err, "invalid authority address")
	}

	// TODO: Handle the message

	return &types.MsgRegisterResponse{}, nil
}
