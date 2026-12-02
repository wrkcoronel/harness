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
| Ferramentas | Caneta, marca-texto, linha, seta, retângulo, elipse, triângulo, losango, texto, borracha e laser |
| Seleção | Selecionar, mover, redimensionar e apagar desenhos |
| Cores e espessura | 8 cores prontas e seletor de cor. A espessura muda com `Ctrl+scroll` |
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

Os atalhos das ferramentas seguem o Excalidraw (a tecla e o número aparecem em cada botão da barra lateral):

| Ferramenta | Teclas |
| --- | --- |
| Selecionar | `V` ou `1` |
| Retângulo | `R` ou `2` |
| Losango | `D` ou `3` |
| Elipse | `O` ou `4` |
| Seta | `A` ou `5` |
| Linha | `L` ou `6` |
| Caneta | `P`, `X` ou `7` |
| Texto | `T` ou `8` |
| Borracha | `E` ou `0` |
| Laser | `K`: um canetão que desaparece sozinho um pouco depois de soltar o mouse. Cor da barra lateral e espessura no `Ctrl+scroll` |
| Triângulo, marca-texto, print de área | `G`, `M`, `S` |

Outros atalhos:

| Tecla | Ação |
| --- | --- |
| `F8` | Abrir ou fechar o Overdraw |
| `Esc` | Tirar a seleção; sem seleção, fecha o Overdraw |
| `Tab` | Esconder ou mostrar a barra lateral |
| `Shift` ao desenhar | Manter proporção (quadrado, círculo, ângulos de 45°) |
| `Alt` ao desenhar | Desenhar a partir do centro |
| `Ctrl+Z` / `Ctrl+Shift+Z` (ou `Ctrl+Y`) | Desfazer / refazer |
| `Ctrl+C`, `Ctrl+X`, `Ctrl+V`, `Ctrl+D` | Copiar, recortar, colar e duplicar a forma selecionada |
| Setas (`Shift`: 10 px) | Mover a forma selecionada |
| `Del` | Apagar a seleção |
| `Ctrl+Shift+C` | Copiar a tela inteira, com os desenhos, como imagem (sem seleção, `Ctrl+C` faz o mesmo) |
| `S` | Print de uma área: selecione, e a imagem vai para a área de transferência (sem salvar arquivo) com uma miniatura no canto |
| `Ctrl+S` | Salvar PNG |
| `Ctrl+L` ou `Ctrl+Delete` | Limpar o desenho |
| `Ctrl+Q` | Sair do Overdraw (também pelo ícone da bandeja) |
| `Ctrl+scroll` | Mudar a espessura/tamanho da ferramenta ou da seleção |
| `Shift+scroll` | Girar a forma selecionada de 15° em 15° |
| Bolinha da seleção | Arraste para girar a forma (com `Shift`, de 15° em 15°) |
| Quadrados da seleção | Arraste para mudar a largura e a altura da forma |
| Clicar numa cor | Com uma forma selecionada, muda a cor dela |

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

Também dá para abrir pelo [`scripts/start.bat`](scripts/start.bat) (Windows) ou pelo [`scripts/start.sh`](scripts/start.sh) (Linux). Para abrir o Overdraw já na inicialização, use `python overdraw.py --show`.

Em Wayland puro não há atalho global nem captura de tela pelo X11. Nesse caso, rode pelo XWayland ou associe um atalho do sistema ao comando `kill -USR1 <pid>`, que abre e fecha o Overdraw.

Para trocar o atalho ou a pasta de saída, edite `HOTKEY` e `SAVE_DIR` no topo de [`overdraw.py`](overdraw.py). Os PNGs vão para `~/Pictures/Overdraw` por padrão.

## Instalador (Windows)

`scripts\build.bat` gera `installer\Overdraw-Setup.exe` (precisa do [Inno Setup 6](https://jrsoftware.org/isdl.php)). O instalador não pede administrador e instala em `%LOCALAPPDATA%\Programs\Overdraw`. Cria o atalho no Menu Iniciar (o Overdraw aparece na busca do Windows) e, se marcado, abre com o Windows, com um ícone na bandeja. Para remover, use Configurações > Aplicativos > Overdraw, ou procure "Overdraw" no Menu Iniciar e escolha Desinstalar.

## Sempre ativo

Para o Overdraw abrir sozinho e ficar esperando o `F8`:

```bash
./scripts/install.sh
```

```powershell
scripts\install.bat
```

No Linux vira um serviço de usuário do systemd: inicia com a sessão gráfica e reinicia se cair (`systemctl --user status overdraw`). Em Wayland, abra e feche com `systemctl --user kill -s USR1 overdraw`.

No Windows cria um atalho na pasta Inicializar e abre ao entrar na sessão. Não é um serviço do sistema porque serviços não enxergam a área de trabalho nem recebem atalhos globais.

Para remover, use `./scripts/uninstall.sh` ou `scripts\uninstall.bat`.

## Mapa do projeto

```text
overdraw/
├── overdraw.py                       Aplicativo completo (atalho, ferramentas, bandeja e salvamento)
├── requirements.txt                  Pillow, pystray (e python-xlib no Linux)
├── scripts/                          Abrir, instalar e gerar o executável
│   ├── start.bat / start.sh          Abrir em segundo plano (Windows / Linux)
│   ├── install.bat / install.sh      Abrir ao entrar na sessão (Windows) / serviço de usuário (Linux)
│   ├── uninstall.bat / uninstall.sh  Desfazem a instalação
│   ├── build.bat                     Gera dist/Overdraw.exe e o instalador
│   └── overdraw.iss                  Script do instalador (Inno Setup)
├── assets/                           Ícones
│   ├── app/                          Ícone do programa (SVG de origem, .ico e .png)
│   └── ui/                           Ícones da interface e o gerador (gerar_icones.py)
├── docs/img/                         Prints usados neste README
└── README.md                         Apresentação e guia
```
