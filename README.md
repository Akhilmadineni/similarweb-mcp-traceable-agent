# Traceable competitive intelligence with Similarweb MCP and Python

This is the runnable companion to DZone article 3712765. All bundled traffic values are **invented instructional fixtures**, not Similarweb estimates and not claims about the named companies. The offline client is a local test double, not an MCP server. It exercises the retrieval, persistence, normalization, comparison and reporting pipeline without network or credentials. The live adapter and optional LLM path are implemented but untested against actual accounts.

## Install and reproduce (Python 3.11+)

The [companion project](https://github.com/Akhilmadineni/similarweb-mcp-traceable-agent) contains the complete implementation in [`agent.py`](https://github.com/Akhilmadineni/similarweb-mcp-traceable-agent/blob/main/agent.py). Clone the repository using the commands below, or download a ZIP and run the commands after `cd` from the extracted project directory.

```bash
git clone https://github.com/Akhilmadineni/similarweb-mcp-traceable-agent.git
cd similarweb-mcp-traceable-agent
python3 -m venv .venv
source .venv/bin/activate
python agent.py fixture --scenario success --out outputs/success
python agent.py fixture --scenario missing --out outputs/missing
python -m unittest discover -s tests -v
```

On Windows activate with `.venv\Scripts\activate` and use `python` instead of `python3`. No packages are required for the offline scenario or tests. Output directories must be new; choose a different path for a repeat run. `examples/success/` and `examples/missing/` contain the actual generated briefs, evidence envelopes, normalized data and comparisons. Console output and test output are also in `examples/`. The default scope is estimated monthly desktop visits in the US for `asana.com`, `monday.com`, `clickup.com` in September and October 2026. The missing fixture changes only the October ClickUp value to null.

## Live discovery (optional, not validated here)

```bash
python -m pip install -r requirements-live.txt
cp config.example.json config.local.json
# Export an actual entitled key securely, not a placeholder:
export SIMILARWEB_API_KEY='<credential>'
python agent.py discover --config config.local.json --out outputs/discovery
```

`.env.example` documents environment variables; it is not automatically loaded. Use the official endpoint and API-key access method confirmed by Similarweb for the account. Streamable HTTP is the SDK transport used in this example; Similarweb's actual endpoint compatibility and auth must be confirmed. The discovery command saves the account-specific tool catalog; it does not call a data tool. Live dependency installation and authenticated requests have not been executed in this environment. The direct dependency pins are not a transitive lockfile.

Review `outputs/discovery/tools.json` and confirm a single traffic tool that accepts one domain and two months. Complete `live.tool_name`, `live.argument_template`, `live.response_map` and `live.expected_metadata` in `config.local.json` only after verifying the actual response contract with Similarweb. `argument_template` supports placeholders `$domain`, `$months`, `$start_month`, `$end_month`, `$country`, `$device`, `$metric`, `$granularity` and `$unit`; keys and literal provider-specific values must match the discovered schema. Response paths are JSON Pointers, with `domain`, `country`, `device`, `metric`, `granularity`, `unit`, `rows` pointing into the response object and `period`, `value` relative to each row. `expected_metadata` contains the actual provider-returned values for country/device/metric/granularity/unit that correspond to the configured scope. A response without verifiable scope metadata is rejected; if the actual contract differs, revise and test the adapter rather than inventing fields or copying scope metadata from the request. Only nonnegative integer visit counts or nulls are supported by this tutorial; if provider estimates are fractional, define and test an explicit numeric policy before adapting. Confirm the latest two *published* complete consecutive months common to the domains using the provider's availability information, set `months`, and then set `availability_confirmed` to true. This flag is an operator assertion, not automated availability discovery. See LIVE_VALIDATION.md.

```bash
python agent.py live --config config.local.json --out outputs/live-run
```

Only the selected discovered tool is allowed, with a maximum of three retrieval calls. A tool error or incompatible response stops the run. A missing monthly value in a scope-valid response remains null. Live response files may contain licensed data; keep them private, sanitize any samples and obtain permission before sharing. Do not commit credentials, live response files, or `config.local.json`.

## Optional LLM-assisted investigation

The default fixture run is deterministic and does not invoke an LLM. The `--llm` option uses the OpenAI Responses API to select one approved follow-up action from normalized comparison records. Python renders all numerical statements. An unapproved response fails rather than entering the report. This optional provider path has not been tested with credentials; only enable it with authorization to send the selected data to the provider. Set `OPENAI_API_KEY` and `OPENAI_MODEL` to a supported model, then run:

```bash
python agent.py fixture --scenario success --out outputs/llm-demo --llm
```

## References

- https://developers.similarweb.com/docs/similarweb-mcp
- https://docs.similarweb.com/api-v5/mcp-integration/mcp-setup
- https://developers.similarweb.com/docs/cursor-mcp-integration
- https://github.com/modelcontextprotocol/python-sdk
