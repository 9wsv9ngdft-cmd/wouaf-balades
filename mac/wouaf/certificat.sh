#!/bin/sh
# Fabrique le certificat du Mac pour Wouaf Balades : sh certificat.sh <nom>.local <dossier>
# L'autorité ne peut valoir que pour ce nom (nameConstraints), et sa clé est détruite aussitôt : personne ne peut s'en servir pour autre chose.
set -eu
NOM=$1; DIR=$2; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
umask 077
cat > "$T/ca.cnf" <<FIN
[req]
distinguished_name=dn
x509_extensions=ca
prompt=no
[dn]
CN=Essai Wouaf
[ca]
basicConstraints=critical,CA:TRUE,pathlen:0
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
nameConstraints=critical,permitted;DNS:$NOM,excluded;IP:0.0.0.0/0.0.0.0,excluded;IP:0:0:0:0:0:0:0:0/0:0:0:0:0:0:0:0
FIN
cat > "$T/mac.ext" <<FIN
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:$NOM
authorityKeyIdentifier=keyid
FIN
openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 90 -config "$T/ca.cnf" -keyout "$T/ca.key" -out "$T/ca.crt" 2>/dev/null
openssl req -newkey rsa:2048 -nodes -sha256 -subj "/CN=Mac de la maison" -keyout "$T/mac.key" -out "$T/mac.csr" 2>/dev/null
openssl x509 -req -sha256 -days 90 -in "$T/mac.csr" -CA "$T/ca.crt" -CAkey "$T/ca.key" -set_serial "0x$(openssl rand -hex 8)" -extfile "$T/mac.ext" -out "$T/mac.crt" 2>/dev/null
openssl verify -CAfile "$T/ca.crt" "$T/mac.crt" >/dev/null
cp "$T/ca.crt" "$T/mac.crt" "$T/mac.key" "$DIR/"
