package gsr

import (
	autocliv1 "cosmossdk.io/api/cosmos/autocli/v1"

	"gsrchain/x/gsr/types"
)

// AutoCLIOptions implements the autocli.HasAutoCLIConfig interface.
func (am AppModule) AutoCLIOptions() *autocliv1.ModuleOptions {
	return &autocliv1.ModuleOptions{
		Query: &autocliv1.ServiceCommandDescriptor{
			Service: types.Query_serviceDesc.ServiceName,
			RpcCommandOptions: []*autocliv1.RpcCommandOptions{
				{
					RpcMethod: "Params",
					Use:       "params",
					Short:     "Shows the parameters of the module",
				},
			},
		},
		Tx: &autocliv1.ServiceCommandDescriptor{
			Service:              types.Msg_serviceDesc.ServiceName,
			EnhanceCustomCommand: true, // only required if you want to use the custom command
			RpcCommandOptions: []*autocliv1.RpcCommandOptions{
				{
					RpcMethod: "UpdateParams",
					Skip:      true, // skipped because authority gated
				},
				{
					RpcMethod:      "Register",
					Use:            "register [referrer]",
					Short:          "Send a register tx",
					PositionalArgs: []*autocliv1.PositionalArgDescriptor{{ProtoField: "referrer"}},
				},
				{
					RpcMethod:      "StartMining",
					Use:            "start-mining ",
					Short:          "Send a start-mining tx",
					PositionalArgs: []*autocliv1.PositionalArgDescriptor{},
				},
				{
					RpcMethod:      "ClaimReward",
					Use:            "claim-reward ",
					Short:          "Send a claim-reward tx",
					PositionalArgs: []*autocliv1.PositionalArgDescriptor{},
				},
				{
					RpcMethod:      "ValidateReferral",
					Use:            "validate-referral [referee]",
					Short:          "Send a validate-referral tx",
					PositionalArgs: []*autocliv1.PositionalArgDescriptor{{ProtoField: "referee"}},
				},
			},
		},
	}
}
