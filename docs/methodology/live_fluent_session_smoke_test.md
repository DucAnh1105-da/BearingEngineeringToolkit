# Live Fluent session smoke test

This check verifies that the current Python environment can start a local
Ansys Fluent session through PyFluent, query the Fluent product version, check
the gRPC server health, and close the session cleanly.

It does **not** import a mesh, configure physics, initialize the solver, or run
iterations. Passing this check is necessary environment evidence for M7.3, not
a completed rotating-wall validation.

## Windows / Ansys 2026 R1

Open PowerShell in the repository and use the same Python environment in which
the toolkit is installed.

1. Confirm the Ansys 2026 R1 installation root. For PyFluent auto-discovery,
   set \`AWP_ROOT261\` to the actual \`v261\` installation directory:

   \`\`\`powershell
   $env:AWP_ROOT261 = "C:\path\to\ANSYS\v261"
   \`\`\`

   Do not include the \`fluent\ntbin\win64\` subdirectory in this variable.
   Use the actual installation path on this machine.

2. If Fluent is not discoverable through the Ansys installation environment
   or PATH, set the executable explicitly:

   \`\`\`powershell
   $env:ANSYS_FLUENT_EXECUTABLE = "C:\path\to\fluent.exe"
   \`\`\`

3. Check the prerequisites:

   \`\`\`powershell
   python -m bearing_toolkit preflight
   \`\`\`

4. Run the short-lived session test:

   \`\`\`powershell
   python examples/cfd/smoke_test_fluent_session.py --cores 1
   \`\`\`

The script prints the Python/PyFluent/Fluent versions, whether the server is
healthy, and whether any common license environment-variable names were
detected. It never prints license-variable values. A missing environment
variable is a warning rather than an automatic failure because a managed
installation may configure licensing through another mechanism; the actual
launch attempt determines whether this environment can start Fluent.

## Acceptance evidence

A successful run must show:

- \`RESULT: PASS\`
- a non-empty Fluent product version
- \`server_healthy: true\`
- \`solver_iterations_run: 0\`
- \`Fluent session closed.\`

Record the complete terminal output with the Python version, PyFluent version,
Fluent version, OS, and run date when attaching evidence to M7.3. Do not include
license values, credentials, or other secrets.

If launch fails, preserve the exception type and message. Common causes include
an incorrect \`AWP_ROOT261\`, a Fluent executable that is not discoverable,
incompatible Python/PyFluent/Fluent versions, and unavailable license access.
A successful process launch alone does not prove that a mesh imports or that a
CFD solution is physically valid.
