# Contributing to Zero-to-Agent Workbench

Contributions that make AI agents easier, clearer, and safer for beginners to learn by building are welcome!

## Ways to Contribute
- Add plain-English **Debug Lab** failure scenarios (`DEBUG_SCENARIOS` in `model_gateway.py`).
- Add safe, zero-dependency everyday sandbox tools ("boring weekly chores") in `SANDBOX_TOOLS`.
- Add or refine **Learner Coach** questions (`CHALLENGE_BANK`) across Layers 1–8.
- Improve cross-browser accessibility and keyboard navigation in `ui/zero_to_agent_workbench.html`.

## Local Development & Verification
1. Fork and clone the repository:
   ```bash
   git clone https://github.com/jesusdelira7-956/zero-to-agent-workbench.git
   cd zero-to-agent-workbench
   ```
2. Run the automated test suite before opening a PR:
   ```bash
   python -m unittest discover -s tests -p "test_*.py" -v
   ```
3. Ensure all Python modules run with standard Python 3.10+ (keep third-party dependencies optional).
