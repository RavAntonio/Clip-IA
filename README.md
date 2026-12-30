# Clip IA: MVP VOD vers YouTube Shorts

Ce projet traite localement les VOD dont la republication est autorisée, crée trois clips verticaux et les programme sur YouTube. Une fois l'upload terminé, YouTube publie les vidéos même si le PC est éteint.

## Architecture

Le code applicatif est séparé en modules à responsabilité unique:

- `clip_ia/config.py`: chargement et validation de la configuration;
- `clip_ia/analysis.py`: sélection heuristique ou via modèle;
- `clip_ia/media.py`: téléchargement, transcription, sous-titres et rendu FFmpeg;
- `clip_ia/youtube.py`: métadonnées et authentification/upload YouTube;
- `clip_ia/pipeline.py`: orchestration du traitement;
- `clip_ia/cli.py`: interface en ligne de commande.

`clip_pipeline.py` reste disponible comme point d'entrée compatible:

```bash
./venv/bin/python clip_pipeline.py --config config.json --dry-run
```

## Installation Ubuntu

```bash
sudo apt install ffmpeg python3-venv
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
cp config.example.json config.json
```

Remplacer l'URL et le nom dans `config.json`. Le champ `authorized` est volontairement explicite: ce pipeline ne doit être utilisé que pour des VOD autorisées. `max_vods_scan` limite à 20 le nombre de VOD récentes inspectées pour trouver la première non traitée; une seule VOD est téléchargée par lancement.

Le premier lancement Whisper télécharge le modèle local choisi. Sur un Acer E5-571G, commencer par `tiny`; `base` est plus précis mais plus lent. Le pipeline utilise le CPU et `int8`.

## Analyse des moments

`"provider": "heuristic"` est le mode gratuit sans autre service: il sélectionne des passages contenant des marqueurs d'énergie. Pour une meilleure sélection sans envoyer de vidéo, installer Ollama et un petit modèle, puis utiliser:

```bash
ollama pull qwen2.5:3b
```

et passer `provider` à `ollama`. Le modèle ne reçoit que le transcript. Gemini est disponible avec `provider: "gemini"` et `GEMINI_API_KEY`; seuls les textes sont envoyés.

## YouTube

Créer un projet Google Cloud, activer **YouTube Data API v3**, créer un client OAuth Desktop et télécharger son JSON sous `client_secret.json`. Le premier upload ouvre le navigateur et crée `youtube_token.pickle`. Les Shorts sont envoyés en privé avec `publishAt`, ce qui les programme aux heures configurées.

Valider la configuration sans effet local ou distant:

```bash
./venv/bin/python clip_pipeline.py --config config.json --dry-run --verbose
```

Le dry-run ne télécharge pas de VOD et ne vérifie pas les binaires lourds; il valide le JSON, l'autorisation déclarée et le provider. Une exécution réelle:

```bash
./venv/bin/python clip_pipeline.py --config config.json
```

## Lancement une fois par jour

Le timer systemd est persistant: s'il était arrêté à l'heure prévue, il rattrape l'exécution au prochain démarrage.

```bash
mkdir -p ~/.config/systemd/user
cp clip-pipeline.service clip-pipeline.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now clip-pipeline.timer
systemctl --user status clip-pipeline.timer
```

Ne pas utiliser `sudo`: les chemins du service sont ceux de l'utilisateur. Pour un VPS, conserver les mêmes scripts et remplacer le timer par un cron ou un timer système; installer FFmpeg, les dépendances Python et stocker les secrets hors Git.

## Limites volontairement MVP

- Un seul streamer est traité par lancement.
- Le sélecteur heuristique est un filet de sécurité, pas une prédiction virale.
- Le cadrage vertical centre toute la vidéo; détection visage/gameplay et montage dynamique viendront ensuite.
- L'API YouTube impose ses quotas et les conditions du compte; le script ne tente pas de contourner ces limites.