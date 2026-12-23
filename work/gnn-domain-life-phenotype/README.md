# GNN Domain — Phenotype

Run synthetic phenotype inference for a human, a fruit fly, an ant and a bee. The four catalog examples use a binary latent trait and a fallible examination to illustrate the effect of explicit exclusion, uncertain observations, duplicated evidence and missing data.

| Model | Taxon | Trait |
|---|---|---|
| human | Homo sapiens | HPO craniosynostosis, `HP:0001363` |
| drosophila | Drosophila melanogaster | DPO uncoordinated behavior, `FBcv:0000416` |
| ant | Formica rufa | Increased antenna size, HAO antenna and PATO increased size |
| bee | Apis mellifera | Increased wing size, HAO wing and PATO increased size |

The ant and bee entity–quality descriptions use local, taxon-scoped example identifiers. The source ontologies provide the component terms. The descriptive class identifiers in these fixtures belong to this example.

- [Human Phenotype Ontology](https://obofoundry.org/ontology/hp.html)
- [Drosophila Phenotype Ontology](https://obofoundry.org/ontology/dpo.html)
- [Hymenoptera Anatomy Ontology](https://obofoundry.org/ontology/hao.html)
- [Phenotypic Quality Ontology](https://obofoundry.org/ontology/pato.html)

## Run offline

Use Python 3.14 or 3.15. The reference runner uses only the standard library.

```sh
python3 -m phenotype infer human
python3 -m phenotype infer drosophila
python3 -m phenotype infer ant
python3 -m phenotype infer bee
sh run.sh check
```

The GNN Markdown specifications are in `studies/`. The reference runner evaluates the binary categorical model in ordinary Python. Its prior and likelihoods are simulation settings. Each connected component of observed assertions with shared source IDs contributes at most one likelihood. Contradictory assertions in a component are reported and left out of the likelihood. Different components are assumed independent.

## Import a phenotype or ontology

```sh
python3 -m phenotype import-phenopacket fixtures/phenopacket.json > phenotype-view.json
python3 -m phenotype export-phenopacket phenotype-view.json

python3 -m phenotype ontology fixtures/synthetic.obo \
  --encoding obo --version 1 --license CC0-1.0 --source-url urn:example
```

The Phenopacket view uses GA4GH Phenopackets v2 JSON. It requires a subject identifier and explicit NCBI taxonomy term. It retains original source JSON and materializes findings with present or excluded status, evidence references, and intact feature metadata. Export verifies the source digest and the unmodified evidence view before returning the source JSON. This adapter checks the fields used by the projection. Validate complete production documents against the upstream v2 schema. [Phenopackets v2 PhenotypicFeature](https://phenopacket-schema.readthedocs.io/en/latest/phenotype.html)

The ontology index accepts OBO and OBO Graphs JSON, plus named classes and explicit named subclass edges in OWL RDF/XML. It keeps original bytes, digest and supplied release provenance. It reports the scope of its index. The indexed view requires an external reasoner for OWL entailments and a separate source for resolved imports. Source URLs are recorded as provenance. Provide ontology files locally and follow their respective licenses.

## Exchange evidence

```sh
python3 -m phenotype apply evidence.json
```

An evidence packet carries `schema_version` 1, `subject_id`, `taxon_id` and a `findings` array. Each finding carries its stable `id`, `term_id`, `status` and one or more `evidence_ids`. Status is `present`, `excluded` or `uncertain`. A trait with no recorded finding is unobserved. The response retains the packet and adds a `phenotype_inference` object keyed by applicable models. Each model lists contributing finding IDs, evidence IDs and the posterior. Each record-format adapter can therefore detect common evidence when receiving a result.

The HPO and DPO example evidence is restricted to the supported human and Drosophila taxa, respectively. The two local entity–quality identifiers are also taxon-bound. Cross-species interpretation requires independently curated and versioned mappings.

## Compare an explicitly mapped quality

```sh
python3 -m phenotype compare phenotype/fixtures/ant.json \
  phenotype/fixtures/bee.json fixtures/shared-quality.json
```

The example compares observations of increased size for different anatomical
entities. The mapping binds each taxon and entity to its own observation and
retains both posteriors and their provenance. It establishes a shared quality
for the example without assigning trait equivalence or sharing observations.

## GNN as the source of trait parameters

The Python reference reads the four GNN Markdown files at startup. The wheel
installs the same sources under `phenotype/studies`. Each trait's JSON
`ModelAnnotation` binds its taxon, term and axis order. For these static
binary models, `D` is the prior and each column of `A` is the conditional
distribution over observation rows for one latent state. Both axes use
present then excluded. The profile requires strictly positive probabilities.
The report includes the source SHA-256 for each model.

Add independent traits with repeated `--model NAME=FILE` arguments. Copy the
human study, assign a distinct term in its annotation and supply the intended
prior and likelihoods. The following example overrides the existing human
model with its own source. An additional name and distinct taxon-term pair
register a new trait. Unconfigured terms appear in `unmodeled_term_ids`.

```sh
python3 -m phenotype apply phenotype/fixtures/human.json --model human=studies/human.gnn.md
```

The import adapter scopes source identity by subject, taxon and evidence
reference. Repeated references are shared evidence. Features without stable
references share a conservative subject-and-trait identity. Conflicting
assertions in a connected evidence group prevent that group from updating
the posterior. Distinct sources require independent measurement assumptions.
Use the original Phenopacket to regenerate any projections created by the
earlier position-based identity scheme.

## Execute deterministic field bindings

The `bind` command accepts JSON packets, imported views and ontology index
results. Each object, array and scalar receives an explicit GNN integer vector
containing the bytes of its compact JSON scalar or opening delimiter. Directed
edges encode containment. The Footer records the variable identity, parent,
JSON type, hex-encoded key, and hex-encoded RFC 6901 pointer for every node.
The root uses a dash for the empty pointer. The Julia standard-library reader
checks declarations, edges, byte counts and the reconstructed document's
SHA-256 before writing any output.

```sh
python3 -m phenotype bind fixtures/phenopacket.json > case.gnn.md
julia --startup-file=no phenotype/reconstruct.jl case.gnn.md
```

The digest covers compact, ASCII-escaped JSON in input key order after
Python JSON decoding. Floating-point values use Python binary64 semantics.
Deterministic replay preserves fields including time, severity, ontology
links and evidence. Only findings with modeled terms and eligible evidence
enter probabilistic trait updates. The native reconstruction test runs when
Julia is on PATH.

## Probabilistic inventory and supplied documents

The pinned inventory covers all named terms in the declared namespaces and
every field in the Phenopackets v2.0.0 Protobuf descriptor closure. Run
`probability-inventory` to stream a JSONL case ledger for the GNN-to-RxInfer
compiler. Each row carries a stable identity, source metadata and a synthetic
observation or a deterministic constraint.

```sh
python3 -m phenotype probability-inventory --summary
python3 -m phenotype probability-inventory --source hp
python3 -m phenotype probability-document fixtures/phenopacket.json
python3 -m phenotype probability-packet phenotype/fixtures/human.json
```

| Pinned ontology | Own terms | Active stochastic terms | Model role |
|---|---:|---:|---|
| HPO 2026-12-09 | 20,606 | 19,999 | Trait presence or selection of an annotation modifier |
| DPO 2026-11-02 | 257 | 252 | Trait presence or selection of an annotation modifier |
| HAO 2023-06-01 | 2,596 | 2,513 | Synthetic anatomical assignment for a hymenopteran observation |
| PATO 2026-10-01 | 2,847 | 1,943 | Synthetic quality assignment given an entity context |
| uPheno 2026-10-19 | 54,198 | 36,737 | Taxon-neutral comparative annotation assignment |

Every obsolete term receives a registry constraint. The uPheno projection
also carries 16,833 directed, explicit links among HPO, DPO and uPheno terms.
The original predicate is preserved, so a subclass edge and a cross-species
match carry different meanings. A link is a structural variable. A
taxon-neutral class case estimates a reviewer's annotation choice. Imported
namespaces in the combined uPheno file have source counts in the inventory.
The own-namespace totals exclude them. A source link carries no likelihood
between species.

The Phenopackets closure has 75 messages and 302 fields, including the tagged
VRS dependency and Protobuf imports. Additional cases cover repetitions and
every named oneof alternative. Booleans and enums have categorical recording
models. Counts use Gamma–Poisson, measurements use Gaussian error, ISO 8601
duration components use lognormal error on positive amounts, and HPO severity
grades use an ordered confusion matrix. Timestamp witnesses use elapsed days
from 2000-01-01 UTC. Numeric quantity observations retain supplied units.
Age components retain declared calendar units. Identifiers, text, references
and imported structures have deterministic semantics. The document compiler
retains unresolved fields structurally and rejects multiple active alternatives
in one oneof group. Arbitrary imported genomic interpretations remain structured
source assertions. The compiler adds no phenotype or clinical risk from them.

Profiles use domain-labeled synthetic priors and noise. The four explicit GNN
trait studies retain their own priors and likelihoods. Additional mapped HPO
and DPO traits use declared synthetic cases only when a matching packet
observation supplies the term and taxon. Uncertain and unobserved trait reports
are neutral under the chosen synthetic ascertainment model. Source groups
contribute at most one observation. Raw values keep their deterministic GNN
binding alongside stochastic derived quantities.

For a declared ontology dependency, the packet compiler also accepts
`--subclass CHILD PARENT`. It validates a direct within-species subclass
edge and uses a three-state model with child-and-parent, parent-only and
neither. Repeated, entailed assertions from the same source group count once.
Inconsistent shared-source assertions are visible in the unresolved group list.
No generic ontology link is automatically applied as a probabilistic dependency.

### Pins and regeneration

The compact inventory ships with SHA-256 pins and licensing notices in
`phenotype/data/`. It retains identifiers and selected edges while the source
licenses govern reuse of the original artifacts. The source releases are
[HPO](https://obofoundry.org/ontology/hp.html),
[DPO](https://obofoundry.org/ontology/dpo.html),
[HAO](https://obofoundry.org/ontology/hao.html),
[PATO](https://obofoundry.org/ontology/pato.html),
[uPheno](https://obofoundry.org/ontology/upheno.html) and
[Phenopackets v2.0.0](https://github.com/ga4gh/phenopacket-schema/releases/tag/2.0.0).
The descriptor follows the pinned upstream Phenopackets VRS Protobuf submodule
commit `d045bb0c65152a0cb32177dfc21148cc13d40fbe`.

Place each original artifact under its pinned filename in a scratch directory.
Expand the Phenopackets archive and the VRS archive into the
`phenopacket-schema-2.0.0/src/vrs-protobuf` submodule slot. With Protobuf compiler
36.2, build `packet.desc` from `phenopackets/schema/v2/phenopackets.proto` using
`--include_imports` and the package and well-known Protobuf include roots.
The regeneration command uses the optional development dependency
`protobuf`. Ordinary compilation and tests use only the Python standard
library and Julia for native field reconstruction.

```sh
python3 -m phenotype.build_probability_inventory SCRATCH probability-inventory.json.gz
```

The builder requires every source and descriptor digest to match its pin,
then emits a deterministic compact projection for the same inputs.

### Native field-profile execution

The wheel includes the RxInfer 6.1.0 manifest and a synthetic
`field-sample.gnn.md` model under `phenotype/native`. Use Julia 1.13 and
instantiate that project before executing. The package CLI compiles
a JSON array of up to 512 case objects to GNN with `compile`, renders GNN
using `render`, and invokes pinned RxInfer using `execute`.

```sh
python3 -m phenotype.probabilistic_fields execute MODEL.gnn.md model.jl
```

`execute` returns a JSON result with source, artifact and manifest hashes.
Use `--project` to select an instantiated compatible environment. Each
deterministic witness declares its expected constraint outcome in source.

## Post3 joint modeling

The [phenotype replay suite](../trait-suite/README.md) documents joint
activation models, exact clique inference, approximate inference,
conditional annotations and the full dependency ledger. The CLI can use
the existing packet examples or accept v2 time-stamped events.

```sh
python3 -m phenotype.dependencies graph hp --query HP:0001250 > graph.json
python3 -m phenotype.joint_factors compile graph.json graph.gnn.md
python3 -m phenotype.joint_factors execute graph.gnn.md graph.jl
```

All default activation parameters are synthetic. The separate
[empirical estimates](../empirical/README.md) describe recorded observations
within named cohorts. An unrecorded trait carries no exclusion evidence.
Cross-ontology comparisons retain their predicates and source identities.
