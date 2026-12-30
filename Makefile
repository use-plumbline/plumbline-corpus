.PHONY: next check report test lint

RUN = PYTHONPATH=corpusctl/src python3 -m corpusctl

next: ## A finding nobody has reviewed yet. RULE=missing-auth narrows it.
	@$(RUN) next $(if $(RULE),--rule $(RULE))

check: ## Validate every review, and that the report is current
	$(RUN) check
	$(RUN) report --check docs/second-reviews.md

report: ## Rewrite docs/second-reviews.md
	$(RUN) report > docs/second-reviews.tmp && mv docs/second-reviews.tmp docs/second-reviews.md

# Needs: python3 -m pip install -r corpusctl/requirements-dev.txt
test:
	cd corpusctl && python3 -m pytest -q

lint:
	cd corpusctl && python3 -m ruff check . && python3 -m ruff format --check .
