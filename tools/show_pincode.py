from sys import argv, exit as sysexit
from getpass import getpass

from app.harrie5.plugins.encpin import derive_key_material, read_pinfile


def main():
    if len(argv) < 3:
        print("usage: %s path/to/pinfile/to/decrypt path/to/salt/file" % argv[0])
        sysexit(0)
    if argv[1] == argv[2]:
        print("Cannot use the same file as pinfile and saltfile")
        sysexit(1)
    pinfile = argv[1]
    saltfile = argv[2]

    passphrase = getpass("Give passphrase for encryption (doesnt echo):").encode('ascii')
    derived_key = derive_key_material(passphrase, saltfile)
    print(read_pinfile(pinfile, derived_key))


if __name__ == '__main__':
    main()
