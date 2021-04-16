from requests.exceptions import MissingSchema, HTTPError
import json
from app.harrie5.utils.api import HarrieSession
from app.harrie5.config import config
import pytest

HARRIE4_LOCATION = "https://127.0.0.1:8765/"

@pytest.fixture
def setup_config():
    config['DEFAULT']['harrie4_host'] = HARRIE4_LOCATION

def make_get(harrie4_session, path):
    harrie4_session._host = HARRIE4_LOCATION.rstrip("/")
    return harrie4_session.request("GET", path)

def test_join(setup_config):
    sess = HarrieSession()
    assert sess.join("") == HARRIE4_LOCATION
    assert sess.join("//////////////////////////////////endpoint") == HARRIE4_LOCATION + "endpoint"
    assert sess.join("//////endpoint1///////endpoint2") == HARRIE4_LOCATION + "endpoint1/endpoint2"
    assert sess.join("endpoint") == HARRIE4_LOCATION + "endpoint"
    assert sess.join("/endpoint1/endpoint2") == HARRIE4_LOCATION + "endpoint1/endpoint2"
    assert sess.join("/endpoint/////////////////////////////") == HARRIE4_LOCATION + "endpoint/"

def test_invalid_request_empty_host():
    config['DEFAULT']['harrie4_host'] = ""
    sess = HarrieSession()
    with pytest.raises(MissingSchema):
        sess.request("GET", "inspection_request")

def test_invalid_request_wrong_host():
    config['DEFAULT']['harrie4_host'] = "https://example.com/"
    sess = HarrieSession()
    with pytest.raises(HTTPError):
        sess.request("GET", "inspection_request")

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_invalid_endpoint(composer, harrie4_session):
    with pytest.raises(HTTPError):
        make_get(harrie4_session, "silly_endpoint_name")

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_non_200_response(composer, harrie4_session):
    assert make_get(harrie4_session, "response_code/201") is None

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_bad_response(composer, harrie4_session):
    with pytest.raises(HTTPError) as ex:
        make_get(harrie4_session, "response_code/403")
        assert "403" in ex.message

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_valid_endpoint_no_json(composer, harrie4_session):
    resp = make_get(harrie4_session, "response_code/200")
    assert resp == b"200"

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_valid_endpoint_json(composer, harrie4_session):
    resp = make_get(harrie4_session, "inspection_request")
    json_string = resp.decode('utf8')
    dic = json.loads(json_string)
    assert dic['id']
