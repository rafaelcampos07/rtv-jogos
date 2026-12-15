# RTV — robô dos Jogos de Hoje

Gera `jogos.json` (hoje e amanhã) a cada 30 min no GitHub Actions e publica no GitHub Pages:
https://rafaelcampos07.github.io/rtv-jogos/jogos.json

- Futebol: API-Football (chave no segredo `API_FOOTBALL_KEY`; ~56 dos 100 pedidos/dia).
- NBA, NFL, NHL, MLB: ESPN (grátis, sem chave).
- `importance` (0–100): campeonato, times populares e fase (final/semi). A lista vem ordenada por ela.

Os apps baixam só esse arquivo: a cota da API é gasta aqui, não por usuário.

Rodar local: `API_FOOTBALL_KEY=... python robo.py` (gera `site/jogos.json`).
