<div align="center">

# Overdraw

**Desenhe por cima da tela com um atalho.**

Na reunião, na aula ou no suporte: aperte `F8`, circule o que importa e todo mundo entende na hora. Anotações estilo Excalidraw por cima de qualquer tela do Windows, sem abrir outro programa.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Tkinter](https://img.shields.io/badge/Tkinter-FF6F00?style=flat-square)
![Windows](https://img.shields.io/badge/Windows-0078D6?style=flat-square&logo=windows&logoColor=white)

[Onde usar](#onde-usar) · [Funcionalidades](#funcionalidades) · [Como funciona](#como-funciona) · [Desenvolvimento](#desenvolvimento-local)

![Overdraw: desenhe por cima da sua tela](docs/img/banner-v2.png)

</div>

---

## O que é o projeto

O Overdraw (arquivo `overdraw.py`) captura a tela no momento em que o atalho global é acionado e abre uma camada de desenho por cima dela. Dá para riscar, apontar e explicar algo na própria tela e salvar o resultado em PNG, útil em reuniões, apresentações e suporte.

Funciona no **Windows**, em Python com Tkinter. Avisa na bandeja quando sai uma versão nova.

## Onde usar

Sabe quando você está compartilhando a tela e fala "olha aqui... não, mais pra baixo... essa linha aí"? O Overdraw resolve isso: aperte `F8`, circule o que importa e todo mundo na chamada vê na hora.

![Onde usar o Overdraw: reuniões, aulas, suporte e dados sensíveis](docs/img/usos-v2.png)

| Situação | Como o Overdraw ajuda |
| --- | --- |
| Reuniões e videochamadas (Teams, Meet, Zoom) | Com a tela compartilhada, aperte `F8` e circule, sublinhe ou aponte com seta. O laser (`K`) some sozinho, então dá para ir apontando sem precisar apagar |
| Apresentações e aulas | O fundo liso (branco, escuro ou verde) vira quadro ou lousa na hora, e o cronômetro (`Ctrl+T`) ajuda a controlar o tempo de fala |
| Suporte e tutoriais | Marque o botão certo com seta e texto, selecione a área com `S` e cole o print direto no chat, sem salvar arquivo |
| Dados sensíveis na tela | Antes de compartilhar ou tirar print, embace (`B`) e-mail, valores ou nomes que não podem aparecer |
| Revisão de telas e relatórios | Marque os ajustes em cima do dashboard, do site ou da planilha e mande o PNG para quem vai corrigir |

## Funcionalidades

| Recurso | O que permite fazer |
| --- | --- |
| Atalho global | Abrir e fechar o Overdraw de qualquer programa (padrão `F8`) |
| Aviso de atualização | Ao abrir (e a cada 24 h), confere a última release no GitHub e avisa pelo ícone da bandeja |
| Ferramentas | Caneta, marca-texto, linha, seta, retângulo, elipse, triângulo, losango, texto, borracha, laser, conta-gotas e embaçar |
| Seleção | Selecionar, mover, redimensionar e apagar desenhos |
| Cores e espessura | 8 cores prontas e seletor de cor. A espessura muda com `Ctrl+scroll` |
| Fundo | Desenhar sobre a tela capturada ou sobre fundo liso (branco, escuro, verde ou outra cor) |
| Desfazer e refazer | `Ctrl+Z` e `Ctrl+Y` |
| Salvar | Exportar o desenho em PNG, sem a barra lateral |

![Ferramentas, cores, fundo e ações do Overdraw](docs/img/recursos-v2.png)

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
| Embaçar (censurar) | `B`: arraste sobre a área e ela fica pixelada e borrada. `Ctrl+scroll` muda o tamanho do bloco. Só funciona com o fundo "Tela"; não dá para mover depois, mas dá para desfazer ou apagar com a borracha |
| Conta-gotas | `I`: clique em qualquer ponto da tela e a cor dele vira a cor ativa; a ferramenta volta para a que estava em uso |

<details>
<summary><b>Outros atalhos</b></summary>

| Tecla | Ação |
| --- | --- |
| `F8` | Abrir ou fechar o Overdraw |
| `Esc` | Tirar a seleção; sem seleção, fecha o Overdraw |
| `Tab` | Esconder ou mostrar a barra lateral |
| `Shift` ao desenhar | Manter proporção (quadrado, círculo, ângulos de 45°) |
| `Alt` ao desenhar | Desenhar a partir do centro |
| `Ctrl+Z` / `Ctrl+Shift+Z` (ou `Ctrl+Y`) | Desfazer / refazer |
| `Ctrl+T` | Mostrar/esconder o cronômetro. Clique pausa ou retoma, botão direito zera, arraste para mover |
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

</details>

![Passo a passo: abrir com F8, desenhar e salvar em PNG](docs/img/passos-v2.png)

## Desenvolvimento local

Requer **Python 3** para Windows (o Tkinter já vem no instalador oficial).

```powershell
pip install -r requirements.txt
pythonw overdraw.py
```

Também dá para abrir pelo [`scripts/start.bat`](scripts/start.bat). Para abrir o Overdraw já na inicialização, use `python overdraw.py --show`.

Para trocar o atalho ou a pasta de saída, edite `HOTKEY` e `SAVE_DIR` no topo de [`overdraw.py`](overdraw.py). Os PNGs vão para `Imagens\Overdraw` por padrão.

## Instalador (Windows)

`scripts\build.bat` gera `installer\Overdraw-Setup.exe` (precisa do [Inno Setup 6](https://jrsoftware.org/isdl.php)). O instalador não pede administrador e instala em `%LOCALAPPDATA%\Programs\Overdraw`. Cria o atalho no Menu Iniciar (o Overdraw aparece na busca do Windows) e, se marcado, abre com o Windows, com um ícone na bandeja. Para remover, use Configurações > Aplicativos > Overdraw, ou procure "Overdraw" no Menu Iniciar e escolha Desinstalar.

## Sempre ativo

Para o Overdraw abrir sozinho e ficar esperando o `F8`:

```powershell
scripts\install.bat
```

Cria um atalho na pasta Inicializar e abre ao entrar na sessão. Não é um serviço do sistema porque serviços não enxergam a área de trabalho nem recebem atalhos globais. Para remover, use `scripts\uninstall.bat`.

## Atualizações

Ao iniciar, e depois a cada 24 h, o Overdraw consulta a última release do GitHub. Se a versão for maior que a do app, o ícone da bandeja mostra um aviso (uma vez por versão) e o menu ganha o item "Atualizar para vX.Y". Um clique nele baixa o `Overdraw-Setup.exe` da release (conferindo o SHA-256 que o GitHub informa), roda o instalador em modo silencioso e o Overdraw reabre já na versão nova. Se o download falhar, ou se o app estiver rodando pelo `.py`, abre a página da release.

Para lançar uma versão nova, mude `VERSION` em [`overdraw.py`](overdraw.py) e `AppVersion` em [`scripts/overdraw.iss`](scripts/overdraw.iss), gere o instalador e publique a release com a tag `vX.Y` e o `Overdraw-Setup.exe` anexado.

## Mapa do projeto

```text
overdraw/
├── overdraw.py                       Aplicativo completo (atalho, ferramentas, bandeja e salvamento)
├── requirements.txt                  Pillow e pystray
├── scripts/                          Abrir, instalar e gerar o executável
│   ├── start.bat                     Abrir em segundo plano
│   ├── install.bat                   Abrir ao entrar na sessão
│   ├── uninstall.bat                 Desfaz a instalação
│   ├── build.bat                     Gera dist/Overdraw.exe e o instalador
│   └── overdraw.iss                  Script do instalador (Inno Setup)
├── assets/                           Ícones
│   ├── app/                          Ícone do programa (SVG de origem, .ico e .png)
│   └── ui/                           Ícones da interface e o gerador (gerar_icones.py)
├── docs/img/                         Prints usados neste README
└── README.md                         Apresentação e guia
```
