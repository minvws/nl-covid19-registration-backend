SHELL = bash
.ONESHELL:

help: ## Show this help.
	@grep "\#\#" $(MAKEFILE_LIST) | \
	sed -e 's/\(^.*:\).[^#]*/\1/' -e 's/\#\#//' | \
	awk -F: '{printf "%- 20s%s\n", $$1":", $$2}'

venv: .venv/touchfile ## Create virtual environment

.venv/touchfile: requirements.txt
	test -d .venv || python3 -m venv .venv
	. .venv/bin/activate; pip install -U pip
	. .venv/bin/activate; pip install -Ur requirements.txt
	touch .venv/touchfile

clean_venv:
	@echo "Cleaning venv"
	@rm -rf .venv

test: ## Run unittests
test: venv
	mkdir -p certs; touch certs/waarisbrenno.crt; touch certs/waarisbrenno.key
	@. .venv/bin/activate; . .env; python3 -m unittest discover tests

requirements: ## Create a new requirements file, use with care!
requirements: .venv/bin/activate 
	@cp requirements.txt requirements.old
	@. .venv/bin/activate && pip freeze > requirements.txt

db: ## Create temporary database in container
	# Note: this works on Fedora with podman, probably needs some more generic fix
	@podman run --rm --name harriedb -d -e POSTGRES_PASSWORD=geheimpje -p 5432:5432 -v $(PWD)/db_data/:/docker-entrypoint-initdb.d/:Z postgres

clean: ## Cleanup
clean: clean_venv
	@find -iname "*.pyc" -delete
