# Registration Backend (nl-covid19-registration-backend)
Data enrichment, validation and data transfer between secure and insecure zone.


What it does now:

* Receive vaccination, administer and enrich
* Administrant creation (from witvis, administrant.py, can be run standalone)


What it might do in the future:

* Administrant request creation

Important notes

* CoronaCheck has an `identityHash` that is used in the APIs. The registration backend also has an `identityhash` which is totally different.

## Requirements

* Python >= 3.8.5
* Openssl with pkcs11 support ```brew install openssl@3 opensc```

## Installation

```bash
make setup
```

For MacOS, in harrie5.conf:
* update the openssl_bin to the homebrew
* update the hsm_pkcs_module and yubi_pkcs_module to the homebrew variant 

## Create a development config file

```bash
make create-dev-env-file
```

## Unit testing
To start testing you need to make sure pytest and testcontainers have been installed (defined in requirements-dev.txt, use `make requirements-dev`). In order to start testing you 
also need to install the registration backend locally. This is done by executing the command `make local_install`.

You can run 3 types of tests: all tests, integration tests & unittests. Respectively:

```bash
make test
make itests
make utests
```

## Running

```bash
systemctl start nl-covid19-registration-backend-vaccinations
systemctl start nl-covid19-registration-backend-account_requests
```

## HSM/Yubikey/Utimaco Configuration
The Yubikey and Utimaco HSM configuration requires the following settings:

hsm\_pkcs\_module = path to the pkcs11 .so file for the utimaco

hsm\_slot\_label = token label of the slot for the utimaco

hsm\_pin\_file = location of the file containing the pincode for the utimaco

yubi\_pkcs\_module = path to the pkcs11 .so file for the yubikey

yubi\_pin\_file = location of the file containing the pincode of the yubikey

yubi\_slot\_label = token label of the slot for the yubikey

yubi\_key\_serial = hex serial id for the rsa key in the yubikey


There are also a few optional settings:

hsm\_disabled = defaults to False, when True, disables the use of the Utimaco HSM 

yubi\_disabled = defaults to False, when True disables the use of the Yubikey HSM

pinfile\_encryption = defaults to False, when True, uses encrypted pinfiles

salt\_file = required if pinfile\_encryption is True; defines the file that contains the salt for the PKBDF2 key 

## Changing from unencrypted to encrypted pinfile

Step 1: have the pin\_code\_ temporarily available somewhere outside the pinfile (currently in vault)

Step 2: stop running nl-covid19-registration-backend processes ( nl-covid19-registration-backend-vaccinations, nl-covid19-registration-backend-administrators, nl-covid19-registration-backend-account_requests )

Step 3:
- cd /usr/local/nl-covid19-registration-backend/current
- source ./.venv/bin/activate
- python -m tools.encrypt_pincode ./secrets/yubikey.pin secrets/saltfile
- <passphrase + pincode yubikey>
- python -m tools.encrypt_pincode ./secrets/hsm-key-slot1.pin secrets/saltfile
- <passphrase + pincode hsm>

ensure $pinfile is the pinfile you will use in for a HSM in the config; $saltfile is the saltfile defined in the config

Step 3.1: Enter a passphrase (store this in your vault, you will enter this every time you start the program)

Step 3.2: Enter a pincode (this is the pincode related to the HSM related to the pinfile you defined)

Step 4: repeat Step 3, 3.1, 3.2 for the other HSM. ENSURE YOU USE THE SAME PASSPHRASE!!

Step 5: ensure 'saltfile' is defined in the config and is the same you used in step 3 and 4

Step 6: ensure pinfile\_encryption is set to True

Step 7: restart nl-covid19-registration-backend services

Step 7.1: Enter passphrase using systemd-ask-pass compatible mechanisms

Step 8: forget the pincode, it is now saved in the encrypted pinfile

Step 9: Ensure services are running and complain to Nido if it does not work

## Adding an AES encrypted EC key to the HSM

Step 1: Determine if you want - A: a totally new key or - B: A predefined key

Step 1-A: run `python -m tools.create\_hsm\_key

```
brba@nl-covid19-registration-backend$ python3 -m tools.create_hsm_key
no key provided, generating my own key
corrresponding (base64) public key: cd+JuFF7qjeEzlLRVlSrli/O+DdQFKrPCE3dAp7Ke0w=

Save this key in nl-covid19-registration-web's ec.pub file
Starting the creation of token for provided dbkey
New HSM AES key is generated and saved under label: c031b82d80d30ec1a8441536ee31bc6f927a5c14a856cb6c5726080409728333
Saving data object
```

Step 1-B: run `python -m tools.create\_hsm\_key key\_in\_base64

example:
```
brba@nl-covid19-registration-backend$ python -m tools.create_hsm_key UEgdKH1f15AaxzZMbDYe5OVMaERqmFLCpV8pe4ZRNVk=
corrresponding (base64) public key: tBF1G92QmoNJt5CVpEyNZoTcy8/4TmUns3Xo3Etpcyo=
Save this key in nl-covid19-registration-web's ec.pub file
Starting the creation of token for provided dbkey
New HSM AES key is generated and saved under label: afc4afea4b917d64515459e45b6649e7f7c69c776d8e2a1c89aea726e0ff9126
Saving data object
```

Step 2: Copy said public key to nl-covid19-registration-web

## Licensing

The source code of this NL COVID19 Registration WEB Portal is released under the [EUPL license](./LICENSES/EUPL-1.2.txt).
The documentation is released under the [CC0 license](./LICENSES/CC0-1.0.txt).
The EUPL 1.2 and the CC0 do not apply to photos, videos, infographics, fonts or other forms of media.

Please see the [REUSE.toml](./REUSE.toml) file for more details, which follows the [Reuse specfication](https://reuse.software/spec/).