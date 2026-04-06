# TESTING.md

## Testing approach
Testing is split between mechanical checks by Pan and functional/end-to-end validation by Brian.

## Pan-owned checks
Pan should handle:
- syntax/runtime sanity
- targeted checks for changed code
- local command/script execution relevant to the slice
- narrow regression checks near the modified area

## Brian-owned checks
Brian should handle:
- real-world functional testing
- end-to-end workflow validation
- visual and operational sanity
- confirmation that behavior matches the intended outcome

## Human test report template
Use this format when reporting manual test results:

### Scenario
What was tested.

### Expected result
What should have happened.

### Actual result
What happened instead.

### Notes
Anything confusing, fragile, or worth adjusting.

## Note
Specific Meural Canvas test scenarios will be added once the next-phase goals and first implementation slices are defined.
