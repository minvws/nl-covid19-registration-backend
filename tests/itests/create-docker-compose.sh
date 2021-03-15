##
# Shell script exporting temporary environment variables needed to build the test mocking services.
# Not intended to run as standalone script.
##
WD=$(pwd)
export MOCK_SERVICES=$WD/tests/mock_services

export HARRIE4_DOCKERFILE=$MOCK_SERVICES/harrie4/Dockerfile
export HARRIE4_FLASK_APP=$MOCK_SERVICES/harrie4

export TEST_POSTGRES_PASSWORD=branie
export TEST_POSTGRES_USER=branie
export TEST_POSTGRES_DB=backend_db

# SET FLASK_HOST & FLASK_PORT if you need to use a non-default setting.
export FLASK_HOST="0.0.0.0"
export FLASK_PORT=8000

rm -rf docker-compose.yml; 
envsubst < "tests/itests/compose-template.yml" > "tests/itests/docker-compose.yml";
