<div align="center">

# Overdraw

**Desenhe por cima da tela com um atalho.**

Ferramenta de anotações estilo Excalidraw para Windows e Linux: aperte F8, a tela é congelada e você desenha em cima, sem abrir outro programa.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Tkinter](https://img.shields.io/badge/Tkinter-FF6F00?style=flat-square)
![Windows](https://img.shields.io/badge/Windows-0078D6?style=flat-square&logo=windows&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-FCC624?style=flat-square&logo=linux&logoColor=black)

[Funcionalidades](#funcionalidades) · [Como funciona](#como-funciona) · [Desenvolvimento](#desenvolvimento-local)

![Overdraw: desenhe por cima da sua tela](docs/img/banner.png)

</div>

---

## O que é o projeto

O Overdraw (arquivo `overdraw.py`) captura a tela no momento em que o atalho global é acionado e abre uma camada de desenho por cima dela. Dá para riscar, apontar e explicar algo na própria tela e salvar o resultado em PNG, útil em reuniões, apresentações e suporte.

Funciona no **Windows** e no **Linux (X11)**, em Python com Tkinter.

## Funcionalidades

| Recurso | O que permite fazer |
| --- | --- |
| Atalho global | Abrir e fechar o Overdraw de qualquer programa (padrão `F8`) |
| Multiplataforma | Windows e Linux (X11), com o mesmo `overdraw.py` |
| Ferramentas | Caneta, marca-texto, linha, seta, retângulo, elipse, triângulo, losango, texto e borracha |
| Seleção | Selecionar, mover, redimensionar e apagar desenhos |
| Cores e espessura | 8 cores prontas, seletor de cor e três espessuras por ferramenta |
| Fundo | Desenhar sobre a tela capturada ou sobre fundo liso (branco, escuro, verde ou outra cor) |
| Desfazer e refazer | `Ctrl+Z` e `Ctrl+Y` |
| Salvar | Exportar o desenho em PNG, sem a barra lateral |

![Ferramentas, cores, fundo e ações do Overdraw](docs/img/recursos.png)

## Como funciona

```mermaid
flowchart LR
    A["Atalho F8"] --> B["Captura da tela do monitor ativo"]
    B --> C["Overdraw em tela cheia"]
    C --> D["Desenho com as ferramentas"]
    D --> E["Salvar PNG"]
    D --> F["Esc fecha o Overdraw"]
```

Atalhos principais:

| Tecla | Ação |
| --- | --- |
| `F8` | Abrir ou fechar o Overdraw |
| `Esc` | Fechar |
| `Tab` | Esconder ou mostrar a barra lateral |
| `Shift` | Manter proporção perfeita ao desenhar formas |
| `Ctrl+scroll` | Mudar o tamanho da ferramenta ou da seleção |
| `Ctrl+S` | Salvar PNG |
| `Del` | Apagar a seleção |

As teclas de cada ferramenta aparecem na barra lateral (`P` caneta, `H` marca-texto, `R` retângulo, `T` texto, `E` borracha e assim por diante).

![Passo a passo: abrir com F8, desenhar e salvar em PNG](docs/img/passos.png)

## Desenvolvimento local

Requer **Python 3** com Tkinter.

**Windows** (o Tkinter já vem no instalador oficial):

```powershell
pip install -r requirements.txt
pythonw overdraw.py
```

**Linux** (X11):

```bash
sudo apt install python3-tk
pip install -r requirements.txt
python3 overdraw.py
```

Também dá para abrir pelo [`start.bat`](start.bat) (Windows) ou pelo [`start.sh`](start.sh) (Linux). Para abrir o Overdraw já na inicialização, use `python overdraw.py --show`.

Em Wayland puro não há atalho global nem captura de tela pelo X11. Nesse caso, rode pelo XWayland ou associe um atalho do sistema ao comando `kill -USR1 <pid>`, que abre e fecha o Overdraw.

Para trocar o atalho ou a pasta de saída, edite `HOTKEY` e `SAVE_DIR` no topo de [`overdraw.py`](overdraw.py). Os PNGs vão para `~/Pictures/Overdraw` por padrão.

## Sempre ativo

Para o Overdraw abrir sozinho e ficar esperando o `F8`:

```bash
./install.sh
```

```powershell
install.bat
```

No Linux vira um serviço de usuário do systemd: inicia com a sessão gráfica e reinicia se cair (`systemctl --user status overdraw`). Em Wayland, abra e feche com `systemctl --user kill -s USR1 overdraw`.

No Windows cria um atalho na pasta Inicializar e abre ao entrar na sessão. Não é um serviço do sistema porque serviços não enxergam a área de trabalho nem recebem atalhos globais.

Para remover, use `./uninstall.sh` ou `uninstall.bat`.

## Mapa do projeto

```text
overdraw/
├── overdraw.py        Aplicativo completo (atalho, ferramentas e salvamento)
├── start.bat          Abrir no Windows sem janela de console
├── start.sh           Abrir no Linux em segundo plano
├── install.sh         Instala como serviço de usuário (Linux)
├── uninstall.sh       Remove o serviço (Linux)
├── install.bat        Abre ao entrar no Windows
├── uninstall.bat      Remove da inicialização (Windows)
├── docs/img/          Prints usados neste README
├── requirements.txt   Pillow (e python-xlib no Linux)
└── README.md          Apresentação e guia
```
