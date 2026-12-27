# License scope and provenance decision

This file records the repository's file-scoped licensing intent. It is not a legal
opinion and does not replace confirmation that each contribution may be distributed.

## Project-owned Python source

The Apache License 2.0 text in the repository root applies only to project-owned
Python source modules under `src/bearing_toolkit/` that carry
`SPDX-License-Identifier: Apache-2.0`, subject to confirmation of contribution
rights. The presence of the root license file does not apply Apache-2.0 to every
file in the repository.

## PyMechanical-derived source

The adapted portion of
`src/bearing_toolkit/simulation/ansys_workflows.py` is attributed to the official
Ansys PyMechanical valve example at immutable upstream commit
`6df1ccb091e1b41b717f1a3e12527e72d7a92fc3`. Its separate MIT attribution and
copyright notice are recorded in `THIRD_PARTY_NOTICES.md`. This notice applies only
to the identified adapted portion.

## Excluded pending provenance and rights review

The following are not included in the Apache-2.0 grant described above:

- Documentation and reports.
- Synthetic workflow sample data and generated artifacts.
- Web assets and other files without the Apache SPDX identifier.
- External images, fonts, examples, and other assets unless their individual terms
  and provenance are documented.

Existing rights and third-party terms continue to apply to excluded material.
Ansys products, licenses, trademarks, and proprietary components are not granted
or redistributed by this repository.

## Packaging

The wheel includes the Apache license text and the scoped third-party notice as
license metadata. Including these files in a distribution does not extend either
license to unrelated repository content.
