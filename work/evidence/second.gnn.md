# Synthetic second trait

## GNNSection
ActInfPOMDP

## GNNVersionAndFlags
GNN v1

## ModelName
Synthetic second trait

## ModelAnnotation
{"taxon_id": "NCBITaxon:9606", "term_id": "EXAMPLE:SecondTrait", "axes": ["present", "excluded"]}

## StateSpaceBlock
A[2,2,type=float]
D[2,type=float]
s[2,type=int]
o[2,type=int]

## Connections
D>s
s>o
A>o

## InitialParameterization
A={{0.9,0.1},{0.1,0.9}}
D={0.4,0.60}

## Equations
A[o,s] = P(exam result o | trait state s).
The posterior is proportional to D[s] times the likelihood for each independent exam.

## Time
Static

## ActInfOntologyAnnotation
s=HiddenState
o=Observation
A=LikelihoodMatrix
D=InitialStatePrior

## Footer
State and observation axes are ordered present, excluded. Execute the reference update with python3 -m phenotype infer human.
