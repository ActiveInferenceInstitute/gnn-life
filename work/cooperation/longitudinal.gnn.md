# Synthetic longitudinal record and phenotype cooperation

## GNNSection
ActInfPOMDP

## GNNVersionAndFlags
GNN v1

## ModelName
Synthetic longitudinal record and phenotype cooperation

## ModelAnnotation
A latent clinical indicator evolves over four windows. A latent phenotype depends on that indicator in each window. The record and phenotype channels each have their own measurement likelihood. The target phenotype is HP:0001363 in an invented human example. All probabilities are simulator parameters.

## StateSpaceBlock
s[2,type=int]
s_next[2,type=int]
h[2,type=int]
record_report[2,type=int]
phenotype_report[2,type=int]
D[2,type=float]
B[2,2,type=float]
K[2,2,type=float]
A[2,2,type=float]
L_exam[2,2,type=float]
query_cost[2,type=float]
query_policy[3,type=int]

## Connections
D>s
s>s_next
B>s_next
s>h
K>h
s>record_report
A>record_report
h>phenotype_report
L_exam>phenotype_report
s_next>query_policy
A>query_policy
K>query_policy
L_exam>query_policy
query_cost>query_policy

## ModelParameters
num_states: 2
num_observations: 2
num_actions: 1

## InitialParameterization
D={0.72,0.28}
B={{0.81,0.23},{0.19,0.77}}
K={{0.93,0.36},{0.07,0.64}}
A={{0.86,0.24},{0.14,0.76}}
L_exam={{0.91,0.17},{0.09,0.83}}
query_cost={0.28,0.06}

## Equations
s_0 ~ Categorical(D)
s_next ~ DiscreteTransition(s,B)
h ~ DiscreteTransition(s,K)
record_report ~ DiscreteTransition(s,A)
phenotype_report ~ DiscreteTransition(h,L_exam)
query_policy = argmax(information_about_next_s - query_cost)

## Time
Dynamic
DiscreteTime
ModelTimeHorizon=4

## ActInfOntologyAnnotation
s=HiddenState
s_next=HiddenState
h=HiddenState
record_report=Observation
phenotype_report=Observation
A=LikelihoodMatrix
L_exam=LikelihoodMatrix
B=TransitionMatrix
K=TransitionMatrix
D=InitialStatePrior

## Footer
Each binary axis is ordered absent then present. Matrix columns represent parents. The two costs apply to a record exam and a phenotype exam in that order. For synthetic cooperative replay run longitudinal.py.
