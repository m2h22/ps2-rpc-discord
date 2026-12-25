# PS2 RPC Discord

Mostra no Discord o jogo que você está rodando no PCSX2.

<p align="center"><img src="docs/cartao-perfil.png" alt="Cartão no perfil do Discord"></p>
<p align="center"><img src="docs/lista.png" alt="Status na lista de membros"></p>

Aparecem o nome do jogo, “PlayStation 2”, o código do jogo, a capa e o tempo jogado. O status some quando você fecha o jogo.

[![Último release](https://img.shields.io/github/v/release/m2h22/ps2-rpc-discord?label=download)](https://github.com/m2h22/ps2-rpc-discord/releases/latest)
![Windows](https://img.shields.io/badge/Windows-10%2F11-blue)
![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

## Usar

1. Baixe o `PS2Presence.exe` na página de [Releases](https://github.com/m2h22/ps2-rpc-discord/releases/latest).
2. Abra. Na primeira vez ele pergunta se deve iniciar com o Windows (dá para mudar depois no ícone da bandeja).
3. Abra o Discord e jogue no PCSX2.

O Windows ou o antivírus pode avisar sobre o `.exe`: ele é empacotado com PyInstaller e não é assinado. O código está aqui para conferir.

## Rodar pelo código

```
pip install -r requirements.txt
python ps2_presence.py
```

Para gerar o `.exe`: `pip install pyinstaller` e `pyinstaller --onefile --noconsole ps2_presence.py`. Testes: `pip install pytest` e `pytest`.

## Como funciona

- Lê o título da janela do PCSX2 e acha o serial do jogo no `resources/GameIndex.yaml` do próprio PCSX2.
- A capa vem de [xlenore/ps2-covers](https://github.com/xlenore/ps2-covers).

Licença: MIT.