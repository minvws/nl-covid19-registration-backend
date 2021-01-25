# Encryptie en decryptie van data met openssl

## Het maken van een keypair

```
openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem
```

## Encryptie

```
echo "Hoi !!" | openssl cms -encrypt -aes-256-cbc -outform pem cert.pem > testdata.enc
```

## Decryptie

```
cat testdata.enc | openssl cms -decrypt -aes-256-cbc -inform pem -inkey key.pem
```
