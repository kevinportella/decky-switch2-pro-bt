# Switch 2 Pro BT

Plugin do [Decky Loader](https://decky.xyz) para usar o **Pro Controller do Nintendo Switch 2 por Bluetooth** no Steam Deck.

Hoje o SteamOS só reconhece esse controle por cabo USB. Este plugin instala e gerencia uma ponte Bluetooth LE feita pela comunidade, e o controle passa a aparecer no Steam como um gamepad normal. Tudo é feito por um painel simples no menu de acesso rápido, sem terminal.

> Projeto da comunidade. Não tem relação com a Nintendo, a Valve nem o Decky Loader.

## Como funciona

O plugin **não** contém o driver do controle. Ao tocar em **Instalar ponte**, ele baixa o projeto [trevlars/switch2-controllers-linux](https://github.com/trevlars/switch2-controllers-linux), cria um ambiente Python isolado e instala as dependências (`bleak` e `evdev`). Depois ele inicia e para a ponte por você e cuida do pareamento.

Tudo fica em `~/homebrew/data/switch2-pro-bt/`. Nada é instalado no sistema do SteamOS, então as atualizações do SteamOS não apagam a ponte.

## Requisitos

- Steam Deck com SteamOS e o [Decky Loader](https://decky.xyz) instalado
- Modo desenvolvedor ativado no Decky (para instalar por ZIP)
- Internet na primeira instalação
- Um Pro Controller do Switch 2

## Instalação

1. Baixe o `switch2-pro-bt.zip` na página de [Releases](../../releases).
2. No Decky, abra **⚙ Configurações → Geral** e ative o **Modo desenvolvedor**.
3. Em **Desenvolvedor**, escolha **Instalar plugin a partir de ZIP** e selecione o arquivo.
4. Abra o menu de acesso rápido (botão ⋯) e entre em **Switch 2 Pro BT**.

## Uso

1. Toque em **Instalar ponte** e espere. Pode levar alguns minutos.
2. Toque em **Parear controle**, segure o botão **SYNC** do controle até as luzes varrerem e espere terminar (até 90 segundos).
3. Quando o painel mostrar **Tudo certo** em verde, aperte um botão no controle para ele conectar.
4. Ative **Iniciar com o Deck** para a ponte ligar sozinha nas próximas vezes.

O pareamento é feito pelo plugin. **Não** use o pareamento Bluetooth normal do SteamOS para esse controle.

### Estados do painel

| Cor | Significado |
| --- | --- |
| Verde | Ponte ativa e controle pareado |
| Azul | Instalando ou pareando |
| Amarelo | Falta parear o controle |
| Cinza | Falta instalar ou a ponte está parada |
| Vermelho | Algo falhou. Use **Tentar de novo** ou **Ver detalhes** |

## Problemas comuns

**O painel mostra "Faltou instalar uma dependência".**
O `evdev` às vezes não tem pacote pronto para a sua versão do Python. O plugin já tenta uma alternativa (`evdev-binary`). Toque em **Ver detalhes** para ver o motivo e abra uma issue com o texto.

**O pareamento falha.**
Segure **SYNC** até as luzes do controle varrerem, só então toque em **Parear controle**. Se o controle estiver pareado em outro aparelho, desligue-o antes.

**O controle não conecta depois de pareado.**
Aperte um botão para acordá-lo e confira se o painel mostra **Ponte ativa**. A reconexão ao acordar depende do projeto-base e pode ser instável.

**O painel mostra "Plugin sem resposta".**
O servidor do plugin não carregou. Reinicie o Decky e, se continuar, veja os logs abaixo.

### Logs

O log completo fica em:

```
~/homebrew/data/switch2-pro-bt/bridge/activity.log
```

O log do próprio Decky fica em `~/homebrew/logs/`.

## Desinstalar

No painel, toque em **Desinstalar** (é preciso tocar duas vezes) para apagar a ponte e o ambiente Python. Depois remova o plugin pelo Decky normalmente.

## Limitações

- Depende do projeto-base. O que o controle suporta (vibração, giroscópio, bateria) é o que ele suportar.
- Quando o SteamOS ganhar suporte nativo a Bluetooth para esse controle, este plugin deixa de ser necessário.
- A interface usa o formato antigo de plugins do Decky (`decky-frontend-lib`). Uma versão futura do Decky pode exigir uma migração.

## Créditos

- A ponte Bluetooth é do projeto [trevlars/switch2-controllers-linux](https://github.com/trevlars/switch2-controllers-linux). Este plugin é só uma interface para ela. Confira a licença do projeto original.

## Licença

[MIT](LICENSE)
