package gsr

import (
	"math/rand"

	"github.com/cosmos/cosmos-sdk/types/module"
	simtypes "github.com/cosmos/cosmos-sdk/types/simulation"
	"github.com/cosmos/cosmos-sdk/x/simulation"

	gsrsimulation "gsrchain/x/gsr/simulation"
	"gsrchain/x/gsr/types"
)

// GenerateGenesisState creates a randomized GenState of the module.
func (AppModule) GenerateGenesisState(simState *module.SimulationState) {
	accs := make([]string, len(simState.Accounts))
	for i, acc := range simState.Accounts {
		accs[i] = acc.Address.String()
	}
	gsrGenesis := types.GenesisState{
		Params: types.DefaultParams(),
	}
	simState.GenState[types.ModuleName] = simState.Cdc.MustMarshalJSON(&gsrGenesis)
}

// RegisterStoreDecoder registers a decoder.
func (am AppModule) RegisterStoreDecoder(_ simtypes.StoreDecoderRegistry) {}

// WeightedOperations returns the all the gov module operations with their respective weights.
func (am AppModule) WeightedOperations(simState module.SimulationState) []simtypes.WeightedOperation {
	operations := make([]simtypes.WeightedOperation, 0)
	const (
		opWeightMsgRegister          = "op_weight_msg_gsr"
		defaultWeightMsgRegister int = 100
	)

	var weightMsgRegister int
	simState.AppParams.GetOrGenerate(opWeightMsgRegister, &weightMsgRegister, nil,
		func(_ *rand.Rand) {
			weightMsgRegister = defaultWeightMsgRegister
		},
	)
	operations = append(operations, simulation.NewWeightedOperation(
		weightMsgRegister,
		gsrsimulation.SimulateMsgRegister(am.authKeeper, am.bankKeeper, am.keeper, simState.TxConfig),
	))
	const (
		opWeightMsgStartMining          = "op_weight_msg_gsr"
		defaultWeightMsgStartMining int = 100
	)

	var weightMsgStartMining int
	simState.AppParams.GetOrGenerate(opWeightMsgStartMining, &weightMsgStartMining, nil,
		func(_ *rand.Rand) {
			weightMsgStartMining = defaultWeightMsgStartMining
		},
	)
	operations = append(operations, simulation.NewWeightedOperation(
		weightMsgStartMining,
		gsrsimulation.SimulateMsgStartMining(am.authKeeper, am.bankKeeper, am.keeper, simState.TxConfig),
	))
	const (
		opWeightMsgClaimReward          = "op_weight_msg_gsr"
		defaultWeightMsgClaimReward int = 100
	)

	var weightMsgClaimReward int
	simState.AppParams.GetOrGenerate(opWeightMsgClaimReward, &weightMsgClaimReward, nil,
		func(_ *rand.Rand) {
			weightMsgClaimReward = defaultWeightMsgClaimReward
		},
	)
	operations = append(operations, simulation.NewWeightedOperation(
		weightMsgClaimReward,
		gsrsimulation.SimulateMsgClaimReward(am.authKeeper, am.bankKeeper, am.keeper, simState.TxConfig),
	))
	const (
		opWeightMsgValidateReferral          = "op_weight_msg_gsr"
		defaultWeightMsgValidateReferral int = 100
	)

	var weightMsgValidateReferral int
	simState.AppParams.GetOrGenerate(opWeightMsgValidateReferral, &weightMsgValidateReferral, nil,
		func(_ *rand.Rand) {
			weightMsgValidateReferral = defaultWeightMsgValidateReferral
		},
	)
	operations = append(operations, simulation.NewWeightedOperation(
		weightMsgValidateReferral,
		gsrsimulation.SimulateMsgValidateReferral(am.authKeeper, am.bankKeeper, am.keeper, simState.TxConfig),
	))

	return operations
}

// ProposalMsgs returns msgs used for governance proposals for simulations.
func (am AppModule) ProposalMsgs(simState module.SimulationState) []simtypes.WeightedProposalMsg {
	return []simtypes.WeightedProposalMsg{}
}
