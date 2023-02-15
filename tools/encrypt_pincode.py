from sys import argv, exit as sysexit
from getpass import getpass

from app.harrie5.plugins.encpin import derive_key_material, create_pinfile


def main():
    if len(argv) < 3:
        print("usage: %s path/to/encrypted/pinfile path/to/salt/file" % argv[0])
        sysexit(0)
    if argv[1] == argv[2]:
        print("Cannot use the same file as pinfile and saltfile")
        sysexit(1)
    pinfile = argv[1]
    saltfile = argv[2]

    passphrase = getpass("Give passphrase for encryption (doesnt echo):").encode('ascii')
    pincode = getpass("Give pincode to encrypt (doesn't echo):").encode('ascii')

    aeskey = derive_key_material(passphrase, saltfile)

    create_pinfile(pinfile, aeskey, pincode)

    # uncomment this if you want to see the decrypted pincode (which should be
    # the code you put in as pincode)
    # from app.harrie5.plugins.encpin import read_pinfile
    # print(read_pinfile(pinfile, passphrase, saltfile))


if __name__ == '__main__':
    main()
