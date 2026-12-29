package types

import (
	codectypes "github.com/cosmos/cosmos-sdk/codec/types"
	sdk "github.com/cosmos/cosmos-sdk/types"
	"github.com/cosmos/cosmos-sdk/types/msgservice"
)

func RegisterInterfaces(registrar codectypes.InterfaceRegistry) {
	registrar.RegisterImplementations((*sdk.Msg)(nil),
		&MsgValidateReferral{},
	)

	registrar.RegisterImplementations((*sdk.Msg)(nil),
		&MsgClaimReward{},
	)

	registrar.RegisterImplementations((*sdk.Msg)(nil),
		&MsgStartMining{},
	)

	registrar.RegisterImplementations((*sdk.Msg)(nil),
		&MsgRegister{},
	)

	registrar.RegisterImplementations((*sdk.Msg)(nil),
		&MsgUpdateParams{},
	)
	msgservice.RegisterMsgServiceDesc(registrar, &_Msg_serviceDesc)
}
