# Dehors : les applis de la maison par Tailscale

Les applis du Mac n'acceptent que les adresses de la maison. `passerelle.py` écoute les mêmes ports, **seulement sur l'adresse
Tailscale du Mac**, et leur passe les demandes. Rien n'est ouvert sur Internet ni sur la box. En local, il n'intervient pas.

- Accepte seulement une visite venant d'une adresse Tailscale, avec l'adresse ou le nom Tailscale du Mac, et refuse les demandes d'un autre site.
- `~/.dehors/ports.json` : les ports ouverts (relu toutes les 10 s). Agenda (8095) : seulement le chant d'un oiseau.
- Maison (8103), Chants (8080) et Radio (8090) acceptent déjà Tailscale : ils n'ont pas besoin de ce passage.
- Nouvelle appli qui refuse Tailscale : ajouter son port dans `~/.dehors/ports.json`, et ici. Elle doit écouter avec `SO_REUSEADDR`
  (c'est le cas des serveurs Python `http.server`), sinon elle ne pourrait pas redémarrer pendant que le passage tourne.
- À la maison seulement : caméra, vrai écran, Home Assistant, relais, Wouaf Mac.
- Ne jamais activer Funnel (page publique). Ne pas écrire l'adresse Tailscale du Mac dans ce dépôt public.

Installer : `sh installer.sh`. Tout couper : la commande est en haut de `installer.sh`. Test : `python3 tests/dehors_test.py`.
