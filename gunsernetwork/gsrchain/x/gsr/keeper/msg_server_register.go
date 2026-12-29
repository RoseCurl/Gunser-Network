package keeper

import (
	"context"

	"gsrchain/x/gsr/types"
)

func (k msgServer) Register(ctx context.Context, msg *types.MsgRegister) (*types.MsgRegisterResponse, error) {
	if err := k.register(ctx, msg.Creator, msg.Referrer); err != nil {
		return nil, err
	}
	return &types.MsgRegisterResponse{}, nil
}
