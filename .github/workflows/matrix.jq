# Builds the CI test matrix from matrix.json (used by code-quality.yml and
# release.yml): jq -c -f .github/workflows/matrix.jq .github/workflows/matrix.json
#
# macOS runners are scarce: at most 5 concurrent macOS jobs per account, and
# jobs regularly fail with "The job was not acquired by Runner of type hosted"
# when GitHub runs out of macOS arm64 capacity. So macOS is tested only on the
# oldest and newest CPython; Linux and Windows run the full matrix.
(.python | map(select(startswith("pypy") | not))) as $cpython
| {
    os: .os,
    python: .python,
    exclude: [
      .python[]
      | select(. != $cpython[0] and . != $cpython[-1])
      | {os: "macos-latest", python: .}
    ]
  }
