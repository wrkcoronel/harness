<div align="center">

# Overdraw

**Desenhe por cima da tela com um atalho.**

Quadro de anotações estilo Excalidraw para Windows e Linux: aperte F8, a tela é congelada e você desenha em cima, sem abrir outro programa.

[Funcionalidades](#funcionalidades) · [Como funciona](#como-funciona) · [Desenvolvimento](#desenvolvimento-local)

![Overdraw: desenhe por cima da sua tela](docs/img/banner.png)

</div>

---

## O que é o projeto

O Overdraw (arquivo `quadro.py`) captura a tela no momento em que o atalho global é acionado e abre um quadro por cima dela. Dá para riscar, apontar e explicar algo na própria tela e salvar o resultado em PNG, útil em reuniões, apresentações e suporte.

Funciona no **Windows** e no **Linux (X11)**, em Python com Tkinter.

## Funcionalidades

| Recurso | O que permite fazer |
| --- | --- |
| Atalho global | Abrir e fechar o quadro de qualquer programa (padrão `F8`) |
| Multiplataforma | Windows e Linux (X11), com o mesmo `quadro.py` |
| Ferramentas | Caneta, marca-texto, linha, seta, retângulo, elipse, triângulo, losango, texto e borracha |
| Seleção | Selecionar, mover, redimensionar e apagar desenhos |
| Cores e espessura | 8 cores prontas, seletor de cor e três espessuras por ferramenta |
| Fundo | Desenhar sobre a tela capturada ou sobre fundo liso (branco, escuro, verde ou outra cor) |
| Desfazer e refazer | `Ctrl+Z` e `Ctrl+Y` |
| Salvar | Exportar o quadro em PNG, sem a barra lateral |

![Ferramentas, cores, fundo e ações do Overdraw](docs/img/recursos.png)

## Como funciona

```mermaid
flowchart LR
    A["Atalho F8"] --> B["Captura da tela do monitor ativo"]
    B --> C["Quadro em tela cheia"]
    C --> D["Desenho com as ferramentas"]
    D --> E["Salvar PNG"]
    D --> F["Esc fecha o quadro"]
```

Atalhos principais:

| Tecla | Ação |
| --- | --- |
| `F8` | Abrir ou fechar o quadro |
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
pythonw quadro.py
```

**Linux** (X11):

```bash
sudo apt install python3-tk
pip install -r requirements.txt
python3 quadro.py
```

Também dá para abrir pelo [`iniciar.bat`](iniciar.bat) (Windows) ou pelo [`iniciar.sh`](iniciar.sh) (Linux). Para abrir o quadro já na inicialização, use `python quadro.py --show`.

Em Wayland puro não há atalho global nem captura de tela pelo X11. Nesse caso, rode pelo XWayland ou associe um atalho do sistema ao comando `kill -USR1 <pid>`, que abre e fecha o quadro.

Para trocar o atalho ou a pasta de saída, edite `HOTKEY` e `SAVE_DIR` no topo de [`quadro.py`](quadro.py). Os PNGs vão para `~/Pictures/Quadro` por padrão.

## Mapa do projeto

```text
overdraw/
├── quadro.py          Aplicativo completo (atalho, ferramentas e salvamento)
├── iniciar.bat        Abrir no Windows sem janela de console
├── iniciar.sh         Abrir no Linux em segundo plano
├── docs/img/          Prints usados neste README
├── requirements.txt   Pillow (e python-xlib no Linux)
└── README.md          Apresentação e guia
```
