SHELL = bash
.ONESHELL:

pysrcdirs = app/ tests/
bin = .venv/bin
env = env PATH="${bin}:$$PATH"
DIR := ${CURDIR}

help: ## Show this help.
	@# Create a simple helptext for make targets.
	@# targets with a comment line starting with two hashes will be printed to stdout,
	@# like so;
	@# help:		Show this help.
	@grep "\#\#" $(MAKEFILE_LIST) | sort | \
	sed -e 's/\(^.*:\).[^#]*/\1/' -e 's/\#\#//' | \
	awk -F: '{printf "%- 20s%s\n", $$1":", $$2}'

venv: .venv/make_venv_complete ## Create virtual environment
.venv/make_venv_complete:
	python3 -m venv .venv
	. .venv/bin/activate && ${env} pip install -U pip wheel pip-tools
	. .venv/bin/activate && ${env} python3 -m piptools compile requirements.in
	. .venv/bin/activate && ${env} python3 -m piptools compile requirements-dev.in
	. .venv/bin/activate && ${env} pip install -Ur requirements.txt
	. .venv/bin/activate && ${env} pip install -Ur requirements-dev.txt
	touch .venv/make_venv_complete

setup: config secrets

secrets:
	if [ -d "secrets" ]; then echo "secrets already created" && exit 0; fi
	mkdir -p secrets
	echo '0000' > secrets/yubi.pin
	echo '0000' > secrets/hsm.pin
	docker run -it -v ${DIR}/secrets:/secrets --rm php -r '$$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/ec.pub", base64_encode(sodium_crypto_box_publickey($$keypair))); file_put_contents("/secrets/ec.priv", base64_encode(sodium_crypto_box_secretkey($$keypair)));'
	docker run -it -v ${DIR}/secrets:/secrets --rm php -r '$$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/ec.pub", base64_encode(sodium_crypto_box_publickey($$keypair))); file_put_contents("/secrets/ec.priv", base64_encode(sodium_crypto_box_secretkey($$keypair)));'
	docker run -it -v ${DIR}/secrets:/secrets --rm php -r '$$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/dossier_db_key.pub", base64_encode(sodium_crypto_box_publickey($$keypair))); file_put_contents("/secrets/dossier_db_key.priv", base64_encode(sodium_crypto_box_secretkey($$keypair)));'
	docker run -it -v ${DIR}/secrets:/secrets --rm php -r '$$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/audit_db_key.pub", base64_encode(sodium_crypto_box_publickey($$keypair))); file_put_contents("/secrets/audit_db_key.priv", base64_encode(sodium_crypto_box_secretkey($$keypair)));'
	docker run -it -v ${DIR}/secrets:/secrets --rm php -r '$$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/audit_events.pub", base64_encode(sodium_crypto_box_publickey($$keypair))); file_put_contents("/secrets/audit_events.priv", base64_encode(sodium_crypto_box_secretkey($$keypair)));'
	docker run -it -v ${DIR}/secrets:/secrets --rm php -r '$$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/inspections.pub", base64_encode(sodium_crypto_box_publickey($$keypair))); file_put_contents("/secrets/inspections.priv", base64_encode(sodium_crypto_box_secretkey($$keypair)));'
	docker run -it -v ${DIR}/secrets:/secrets --rm php -r '$$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/redis_export_key.pub", base64_encode(sodium_crypto_box_publickey($$keypair))); file_put_contents("/secrets/redis_export_key.priv", base64_encode(sodium_crypto_box_secretkey($$keypair)));'
	docker run -it -v ${DIR}/secrets:/secrets --rm php -r '$$key = base64_encode(random_bytes(32)); file_put_contents("/secrets/db.key", $$key);'

# Run unit tests and integration tests.
test: venv
	# todo: make sure the required environment vars and files are present.
	# @. .venv/bin/activate && ${env} sh -i tools/github_create_softhsm.sh
	# @. .venv/bin/activate && ${env} sh source tests/env.test
	@. .venv/bin/activate && ${env} pytest --cov=app --cov-config setup.cfg --no-cov-on-fail tests/

# Run unit tests, do not update docker compose.
utests: venv
	@. .venv/bin/activate && ${env} pytest --cov=app --cov-config setup.cfg --no-cov-on-fail tests/utests

# Run integration tests.
itests: venv
	@. .venv/bin/activate && ${env} pytest --cov=app --cov-config setup.cfg --no-cov-on-fail tests/itests

test-report: venv
	@. .venv/bin/activate && ${env} coverage report

testcase: venv  ## Perform a single testcase, for example make testcase case=my_test
	# Perform a single testcase, for example:
	# make testcase case=my_test
	# add -s to pytest to see live debugging output, add  --full-trace  for full tracing of errors.
	@. .venv/bin/activate && ${env} python -m pytest -s -vvv -k ${case}


check: venv ## Check for source issues
	# verify that all pedantic source issues are resolved. todo: build should break if things are wrong here

	# The single double quote is explained in https://black.readthedocs.io/en/stable/the_black_code_style.html
	# We're allowing single quotes out of habit.
	@. .venv/bin/activate && ${env} python3 -m black --check ${pysrcdirs}


fix: venv ## Automatically fix style issues
    # The single double quote is explained in https://black.readthedocs.io/en/stable/the_black_code_style.html
	# We're allowing single quotes out of habit.
	@. .venv/bin/activate && ${env} python3 -m black ${pysrcdirs}

	# autoflake removes unused imports and unused variables from Python code. It makes use of pyflakes to do this.
	@. .venv/bin/activate && ${env} python3 -m autoflake -ri --remove-all-unused-imports ${pysrcdirs}
	${MAKE} check

audit: venv ## Run security audit
    # Performs security audits, todo: should be performed in github actions as well, any should break the build.
	@. .venv/bin/activate && ${env} python3 -m bandit --configfile bandit.yaml -r ${pysrcdirs}

lint: venv  ## Do basic linting
	@. .venv/bin/activate && ${env} pylint app tools tests

pip-compile: ## synchronizes the .venv with the state of requirements.txt
	. .venv/bin/activate && ${env} python3 -m piptools compile requirements.in
	. .venv/bin/activate && ${env} python3 -m piptools compile requirements-dev.in

pip-sync: ## synchronizes the .venv with the state of requirements.txt
	. .venv/bin/activate && ${env} python3 -m piptools sync requirements.txt

pip-sync-dev: ## synchronizes the .venv with the state of requirements.txt
	. .venv/bin/activate && ${env} python3 -m piptools sync requirements.txt requirements-dev.txt

config: ## Create a development config file
config: harrie5.conf

harrie5.conf:	harrie5.conf.j2 dev.conf.json.j2 venv
	@. .venv/bin/activate; python3 -m tools.create_conf

harrie5.conf.j2 dev.conf.json:
	@echo "Missing $@!"
	@exit 1

clean: ## Cleanup
clean: clean_venv

clean_venv:  # Remove venv
	@echo "Cleaning venv"
	@rm -rf .venv

badges:
	# run after qa tools are done. Most useful in the build process.
	. .venv/bin/activate; coverage-badge -o zeiko_code_coverage.svg

# Finer grained development tools:
pip:  venv ## Run pip. Eg. make pip command="install django"
	. .venv/bin/activate && ${env} pip ${command}

# Applications:
run: venv config
	@. .venv/bin/activate && ${env} python3 -m app.harrie5

run-vaccinations: venv
	@. .venv/bin/activate; . .env; python3 -m app.harrie5 vaccinations

valid: lint audit