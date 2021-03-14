SHELL = bash
.ONESHELL:

pysrcdirs = app/ tests/

help: ## Show this help.
	@# Create a simple helptext for make targets.
	@# targets with a comment line starting with two hashes will be printed to stdout, 
	@# like so;
	@# help:		Show this help.
	@grep "\#\#" $(MAKEFILE_LIST) | sort | \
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

# Run unit tests and integration tests.
test: venv
	@. .venv/bin/activate; . .env; env -i tests/itests/create-docker-compose.sh
	@. .venv/bin/activate; . .env; coverage run --include 'app/*' -m pytest tests
	@. .venv/bin/activate; . .env; coverage report
	
# Run unit tests, do not update docker compose.
utests: venv
	@. .venv/bin/activate; . .env; coverage run --include 'app/*' -m pytest tests/utests || true
	@. .venv/bin/activate; . .env; coverage report

# Run integration tests.
itests: venv
	@. .venv/bin/activate; . .env; env -i tests/itests/create-docker-compose.sh
	@. .venv/bin/activate; . .env; coverage run --include 'app/*' -m pytest tests/itests || true
	@. .venv/bin/activate; . .env; coverage report

mock-services: 
	./make-mock-services.sh

badges:
	# run after qa tools are done. Most useful in the build process.
	. .venv/bin/activate; coverage-badge -o zeiko_code_coverage.svg

requirements: ## Create a new requirements file, use with care!
requirements: .venv/bin/activate
	@cp requirements.txt requirements.old
	@. .venv/bin/activate && pip freeze > requirements.txt

requirements-dev: ## Install requirements for development
	@. .venv/bin/activate; pip install -Ur requirements.dev.txt
	# Prevent this being made over and over again:
	@touch $@

db: ## Create temporary database in container
	# Note: this works on Fedora with podman, probably needs some more generic fix
	@podman run --rm --name harriedb -d -e POSTGRES_PASSWORD=geheimpje -p 5432:5432 -v $(PWD)/db_data/:/docker-entrypoint-initdb.d/:Z postgres

check: venv requirements-dev ## Check for source issues
	# verify that all pedantic source issues are resolved. todo: build should break if things are wrong here

	# We're ignoring types from psycopg2, textdistance, nacl.*, pkcs11 and some others
	# Perhaps they can be found in typeshed. Errors suppressed are the following
	# Skipping analyzing '...': found module but no type hints or library stubs
	# todo: Enabling this in a next update, together with the required bugfixes that it has discovered
	# @. .venv/bin/activate; . .env; python3 -m mypy --ignore-missing-imports -p app

	# The single double quote is explained in https://black.readthedocs.io/en/stable/the_black_code_style.html
	# We're allowing single quotes out of habit.
	@. .venv/bin/activate; . .env; python3 -m black --skip-string-normalization --check --line-length=120 ${pysrcdirs}


fix: venv requirements-dev ## Automatically fix style issues
    # The single double quote is explained in https://black.readthedocs.io/en/stable/the_black_code_style.html
	# We're allowing single quotes out of habit.
	@. .venv/bin/activate; . .env; python3 -m black --skip-string-normalization --line-length=120 ${pysrcdirs}

	# autoflake removes unused imports and unused variables from Python code. It makes use of pyflakes to do this.
	@. .venv/bin/activate; . .env; python3 -m autoflake -ri --remove-all-unused-imports ${pysrcdirs}
	${MAKE} check

audit: venv requirements-dev ## Run security audit
    # Performs security audits, todo: should be performed in github actions as well, any should break the build.
	@. .venv/bin/activate; . .env; python3 -m bandit -r ${pysrcdirs}

lint: venv requirements-dev
    # Do basic linting
	@. .venv/bin/activate; . .env; pylint app tools tests

run: venv
    # Replaces run.sh.
	@. .venv/bin/activate; . .env; python3 -m app.harrie5

run-vaccinations: venv
    # Replaces run.sh.
	@. .venv/bin/activate; . .env; python3 -m app.harrie5 --stream=vaccinations

config: ## Create a development config file
config: harrie5.conf.j2 dev.conf.json
	@. .venv/bin/activate; python3 -m tools.create_conf

harrie5.conf.j2 dev.conf.json:
	@echo "Missing $@!"
	@exit 1

clean: ## Cleanup
clean: clean_venv
	@find -iname "*.pyc" -delete
