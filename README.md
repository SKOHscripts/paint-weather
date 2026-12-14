<img align="right" src="default.png" width="300" alt="paint-weather">

Change le fond d'écran GNOME selon la météo (wttr.in), avec une variante jour et nuit. Les fonds d'écran fournis sont générés, en deux thèmes :

- `paint` (par défaut) : dessin kitsch façon MS Paint
- `solarpunk` : village, potager solaire et lac, en SVG

## Installer

```
./install.sh
```

Le script demande la ville, le thème, le dossier des images et un éventuel proxy. Il génère ensuite les images à la résolution de ton écran et active un timer systemd utilisateur qui rafraîchit le fond toutes les 30 minutes.

Pour une installation sans questions :

```
./install.sh --ville Lyon --proxy http://proxy.toto.fr:8080
```

Pour installer le thème solarpunk, ou y passer depuis `paint` :

```
./install.sh --theme solarpunk
```

Chaque thème a son dossier (`~/Images/paint-weather`, `~/Images/solarpunk-weather`) : changer de thème garde les images de l'autre.

`./install.sh --help` liste toutes les options.

## Prérequis

- GNOME (`gsettings`)
- `curl` ou `wget`
- `python3`
- thème `paint` seulement : Pillow, ou `python3-venv` pour que le script l'installe lui-même

Sans Python ni Pillow, utilise tes propres images avec `--images DIR`.

## Personnaliser

- Ville, thème, dossier et proxy : `~/.config/meteo-wallpaper/config`, relu chaque fois. Pour changer de thème, passe par `./install.sh --theme`.
- Visages du soleil et des nuages : dictionnaire `VISAGES` en haut de `gen_wallpapers.py`, puis `./install.sh --regenerer`.
- Couleurs du thème solarpunk : `CIELS`, `NUAGES` et `AMBIANCE` en haut de `gen_solarpunk.py`, puis `./install.sh --regenerer`.
- Images perso : nomme-les `soleil-jour`, `nuageux-nuit`, `pluie-jour`, `orage-nuit`, `neige-jour`, `brouillard-nuit`, etc. (extension libre), plus un `defaut` en repli.

## Tester et dépanner

```
meteo-wallpaper --code 389 --nuit         # force orage de nuit
meteo-wallpaper --dry-run --code 389 --nuit # affiche le fichier choisi sans changer le fond
journalctl --user -u meteo-wallpaper       # logs
systemctl --user list-timers meteo-wallpaper.timer
```

## Désinstaller

```
./install.sh --desinstaller
```

La config et les images sont conservées.
