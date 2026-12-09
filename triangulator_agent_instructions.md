# Triangulator Implementation Instructions for Coding Agent

## Mission

Implement the Triangulator Flask microservice in small, test-driven milestones. The project already contains **placeholder code in the proposed modules** and the user has already written the tests. Replace placeholders and complete implementations without rewriting the project structure unnecessarily.

**Primary rule:** tests define the agreed behavior. Read and run the existing tests before changing code. Do not invent or silently change API, binary, or algorithm contracts.

## Constraints and working practices

- Python 3.10+.
- Flask is the only permitted runtime dependency. Do not add `requests`, NumPy, SciPy, Shapely, or other runtime packages.
- Use Python standard-library modules where needed (e.g. `struct`, `urllib`, `uuid`, `math`, `logging`).
- pytest, coverage, Ruff, and pdoc3 are development tools only.
- Inspect relevant files and tests.

1. Run the focused tests.
2. Implement only what is required for that milestone.
3. Run the focused tests again.
4. Report files changed, commands run, results, and unresolved issues.

- Do not weaken, delete, skip, or alter tests to make implementation pass unless the user explicitly approves a change to the test contract.
- Do not introduce unnecessary abstractions, dependencies, or speculative features.
- Maintain type clarity, meaningful docstrings, and clean error handling.
- Keep imports consistent with the package layout (`triangulator.*`).
- Do not commit changes or perform destructive actions.

## Expected package layout

```text
triangulator/
    __init__.py
    app.py
    encoder.py
    decoder.py
    triangulation.py
    point_set_manager.py
    errors.py

tests/
    conftest.py
    unit/
    integration/
    e2e/
    performance/
```

Check the actual repository and tests for the exact file names and structure; adapt to existing files rather than duplicating them.

## Milestone 0 — Audit and baseline

- Read `PLAN.md`, OpenAPI specs, existing implementation placeholders, and tests.
- Confirm the runtime-dependency restriction and Makefile commands.
- Run the existing test suite to establish the baseline.
- Record failures caused by placeholders versus environment/configuration issues.
- Do not implement functionality yet.

**Exit criteria:** baseline is recorded; contracts and current test layout are understood.

## Milestone 1 — Exceptions (`triangulator/errors.py`)

Implement the exception hierarchy used throughout the application:

- `TriangulatorError` — base application exception.
- `PointSetNotFoundError`
- `PointSetManagerBadRequestError`
- `PointSetManagerUnavailableError`
- `InvalidPointSetDataError`
- `TriangulationError`

Keep the hierarchy and names consistent with existing tests. Keep exceptions simple; avoid unnecessary state or custom constructors unless tests or usage require them.

**Run:** exception unit tests.

**Exit criteria:** all exception tests pass and errors are used consistently.

## Milestone 2 — Binary codecs (`encoder.py`, `decoder.py`)

Implement and validate the PointSet and Triangles binary formats.

### PointSet format

- 4-byte unsigned point count, little-endian.
- Followed by N points, each represented by two 4-byte IEEE-754 floats (x, y), little-endian.
- Layout: `<I` followed by N repetitions of `<ff`.

### Triangles format

- PointSet/vertices portion first, using the same format.
- Then 4-byte unsigned triangle count, little-endian.
- Then each triangle as three 4-byte unsigned vertex indices (`<III`).

### Requirements

- Validate truncated headers, inconsistent lengths, and malformed binary input.
- Validate triangle indices are within the vertex array when decoding.
- Validate triangle index triples are structurally valid (e.g. three distinct indices), as specified by existing tests.
- Raise appropriate errors at module boundaries. Preserve the contract of existing tests; if codec functions raise `ValueError`, map it to domain errors in callers where appropriate.
- Validate inputs to encoding as needed, without overengineering or changing expected interfaces.
- Keep the decoder and encoder symmetrical.

**Run:** binary unit tests and any related tests.

**Exit criteria:** codec tests pass; round-trip and malformed-input tests pass.

## Milestone 3 — Geometry and triangulation (`triangulation.py`)

Implement triangulation without external geometry packages. Use a Delaunay approach such as Bowyer–Watson unless the existing tests or assignment specify another approach.

### Functional requirements

- Public interface remains `triangulate(points)` and returns triangle triples of **original input indices**, not coordinates.
- For fewer than three points, return an empty result.
- Collinear inputs must not produce nondegenerate triangles.
- Handle negative coordinates, decimal coordinates, zero coordinates, and reasonably sized point sets.
- Avoid triangles with repeated vertex indices or zero-area triangles.
- Preserve the relationship between triangle indices and the original input order.
- Handle duplicate points consistently with the existing test contract. Do not arbitrarily redefine duplicate handling.
- Tests for square/grid or other cocircular cases may accept multiple valid triangulations; do not hard-code one diagonal unless tests explicitly require it.
- Use robust-ish floating-point predicates and a documented tolerance where appropriate, but avoid claiming mathematically perfect robustness.
- Do not add a dependency for geometry.

### Implementation approach (suggested)

1. Validate/normalize the input as needed while retaining original indices.
2. Detect insufficient or fully collinear input.
3. Build a sufficiently large super-triangle.
4. Insert points one at a time, identifying circumcircle-containing triangles.
5. Find cavity boundary edges and replace cavity triangles.
6. Remove super-triangle-connected faces.
7. Filter degenerate triangles and map output back to original indices.
8. Verify invariants and test behavior on edge cases.

**Run:** triangulation unit tests after each meaningful algorithm change; then all unit tests.

**Exit criteria:** existing triangulation tests pass; outputs contain valid index triples and no zero-area triangles for tested cases; behavior is documented.

## Milestone 4 — PointSetManager HTTP client (`point_set_manager.py`)

Implement the client to retrieve PointSet data from PointSetManager using **stdlib `urllib`**, not `requests`.

- Build GET URL from configurable PointSetManager base URL and PointSetID.
- Keep URL/configuration easy to override for tests and deployment (e.g. configuration constant or environment variable if compatible with existing design).
- Use a finite timeout.
- Decode successful binary payloads with the PointSet decoder.
- Map HTTP 404 to `PointSetNotFoundError`.
- Map HTTP 400 to `PointSetManagerBadRequestError`.
- Map HTTP 503 and communication failures/timeouts to `PointSetManagerUnavailableError`.
- Map malformed binary payloads to `InvalidPointSetDataError`.
- Handle unexpected status/error cases consistently and without exposing internal details to callers.
- Do not make real network requests during unit tests; mock the urllib boundary.

**Run:** PointSetManager integration/client tests.

**Exit criteria:** client behavior passes tests for success, status mappings, malformed payloads, timeouts, and connection failures.

## Milestone 5 — Flask application and route (`app.py`)

Implement the Flask application factory, preserving the existing interface if present (recommended: `create_app` with injectable fetcher and triangulation function to make tests deterministic).

### Endpoint

- `GET /triangulation/<point_set_id>`

### Behavior

1. Validate the ID as a UUID locally. Invalid UUID must return 400 without calling PointSetManager.
2. Fetch points using the PointSetManager client.
3. Compute triangulation.
4. Encode the vertices and triangle indices in the Triangles binary format.
5. Return binary response with the appropriate content type (typically `application/octet-stream`).
6. Map errors to the status codes and response format specified by `triangulator.yml` and existing tests:
   - invalid ID -> 400
   - missing PointSet -> 404
   - upstream communication unavailable -> 503
   - calculation, malformed upstream data, and internal failures -> 500
   - upstream 400 mapping must follow the agreed tests/spec; do not guess or silently change it.

### Engineering requirements

- Keep application creation injectable/testable.
- Avoid duplicating error-handling logic.
- Do not expose stack traces or internal exception messages in API responses.
- Log useful diagnostic information for unexpected failures.
- Do not swallow errors silently.
- Do not add runtime dependencies.

**Run:** API/e2e tests and then the full test suite.

**Exit criteria:** route behavior, status codes, binary output, and error cases pass the API tests.

## Milestone 6 — Integration and end-to-end review

- Ensure the HTTP client and Flask route work together using mocks or the provided test fixtures.
- Check UUID validation, status mapping, content type, binary structure, and returned indices.
- Keep e2e tests isolated from real external services unless tests explicitly run against a controlled service.
- Verify fixtures and package imports work from the project root.
- Run the entire test suite.

**Exit criteria:** all unit, integration, and e2e tests pass.

## Milestone 7 — Performance, coverage, lint, and documentation

- Run the project's existing performance tests and respect their defined thresholds. Do not invent or loosen thresholds.
- Run coverage and review uncovered code; prioritize meaningful branches, especially error handling.
- Aim for the coverage target defined in project configuration/assignment (if specified, commonly 90%), not by adding meaningless tests or excluding code.
- Run Ruff and fix relevant issues without changing behavior.
- Build documentation using the project's configured pdoc3 command; ensure public functions and modules have useful docstrings.
- Do not modify quality thresholds to make checks pass.

**Run:** project Makefile targets, as available: `make unit_test`, `make perf_test`, `make coverage`, `make lint`, `make doc`, and `make test`.

**Exit criteria:** quality checks pass or any failure is clearly documented with its cause and proposed next step.

## Milestone 8 — Final report

Provide a concise report including:

- Milestones completed.
- Files created/modified.
- Commands executed and pass/fail results.
- Coverage and performance results, if available.
- Known limitations or unresolved issues.
- Any contract ambiguity that needs the user's decision.

Do not claim tests or commands were run if they were not actually executed. Do not mark a milestone complete without verifying its exit criteria.

## Stop conditions / escalation

Stop and ask the user before:

- Changing test expectations or API/binary contracts.
- Adding a runtime dependency.
- Replacing the agreed triangulation interface.
- Making broad structural changes or deleting files.
- Relaxing performance, coverage, or lint requirements.
- Making a behavior choice that the OpenAPI specs/tests do not clearly resolve.

## Recommended execution order

Milestones 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8. Implement sequentially and report at each milestone. Do not attempt to implement the entire project in one uncontrolled pass.
