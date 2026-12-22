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
3. Quando o painel mostrar **Esperando o controle**, aperte um botão no controle. O painel muda para **Controle conectado**, em verde.
4. Ative **Iniciar com o Deck** para a ponte ligar sozinha nas próximas vezes.

O pareamento é feito pelo plugin. **Não** use o pareamento Bluetooth normal do SteamOS para esse controle.

### Escolher o controle

O painel lista os controles pareados na ponte e mostra qual está conectado, com a bateria quando o controle informa. Com mais de um pareado, toque no que você quer usar: a ponte passa a aceitar só ele. **Qualquer um** usa o primeiro que conectar.

- Dois controles iguais têm o mesmo nome. O código entre parênteses é o fim do endereço Bluetooth de cada um. Para saber qual é qual, escolha um e aperte um botão nele.
- Trocar de controle com a ponte ativa reinicia a ponte. Os outros continuam pareados.
- Se você tinha escolhido um controle e parear outro, o novo passa a ser o escolhido.
- A lista só mostra controles da ponte (Switch 2). Controles ligados por cabo ou pelo Bluetooth do SteamOS não aparecem.

### Botões traseiros (GL / GR)

O Pro Controller do Switch 2 tem dois botões atrás, **GL** e **GR**. Com a opção **Botões traseiros GL/GR** ligada no painel (vem ligada), eles chegam ao Steam como botões traseiros do controle, os mesmos códigos que o kernel usa para os botões traseiros do próprio Deck.

Para mapear:

1. Abra um jogo e vá em **Configurações de controle** do Pro Controller 2 (não do Deck).
2. Os dois botões aparecem como **botões traseiros / paddles** (esquerdo e direito). Toque e escolha o que eles fazem.
3. Para macros, use as opções do próprio Steam Input no botão: vários comandos no mesmo botão, atraso entre eles, toque/segurar/toque duplo (ativadores), alternar modo e acorde de botões.

Para conferir se os botões chegam ao Deck, toque em **Testar GL/GR** no painel e aperte os dois botões por 20 segundos. Cada botão acende quando é apertado, e o painel diz onde está o problema:

- **GL e GR estão chegando ao Deck**: a ponte funciona. Se eles não aparecem no Steam, o problema está no Steam.
- **O controle virtual não tem GL/GR**: ligue a opção e reinicie a ponte.
- **Outros botões chegaram, mas GL/GR não**: o controle não está mandando esses dois pela ponte.

Observações:

- O Steam trata o controle externo e os controles do Deck como controles separados. GL/GR funcionam como botões traseiros **do Pro Controller**, com layout próprio por jogo. Eles não viram L4/R4 do Deck.
- Ao mudar a opção com a ponte ativa, o plugin reinicia a ponte sozinho. Reconecte o controle apertando um botão.
- A opção grava um mapa de botões no config da ponte (`~/.config/nso-gc/config.json`), que vale para todos os controles dela. Se você também usa o controle de GameCube pela mesma ponte, deixe a opção desligada.

### Estados do painel

| Cor | Significado |
| --- | --- |
| Verde | Controle conectado |
| Azul | Instalando, pareando ou esperando o controle conectar |
| Amarelo | Falta parear o controle |
| Cinza | Falta instalar ou a ponte está parada |
| Vermelho | Algo falhou. Use **Tentar de novo** ou **Ver detalhes** |

## Problemas comuns

**O painel mostra "Faltou instalar uma dependência".**
O `evdev` às vezes não tem pacote pronto para a sua versão do Python. O plugin já tenta uma alternativa (`evdev-binary`). Toque em **Ver detalhes** para ver o motivo e abra uma issue com o texto.

**O pareamento falha.**
Segure **SYNC** até as luzes do controle varrerem, só então toque em **Parear controle**. Se o controle estiver pareado em outro aparelho, desligue-o antes.

**O controle não conecta depois de pareado.**
Aperte um botão para acordá-lo e confira se a ponte está **Ativa** e se o controle escolhido na lista é esse. A reconexão ao acordar depende do projeto-base e pode ser instável.

**O controle funciona, mas o painel mostra "Esperando o controle".**
Se o painel mostrar **Controle ligado por cabo**, ele está funcionando pelo USB, sem a ponte. Nas versões até a 0.6.0, uma ponte antiga também podia continuar rodando depois que o Decky reiniciava e segurar o controle. A partir da 0.6.1 o plugin encerra essas pontes ao carregar e ao iniciar a ponte.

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
- Os botões traseiros dependem de o Steam reconhecer GL/GR como paddles. Se não aparecerem, abra uma issue com o log.
- Quando o SteamOS ganhar suporte nativo a Bluetooth para esse controle, este plugin deixa de ser necessário.
- A interface usa o formato antigo de plugins do Decky (`decky-frontend-lib`). Uma versão futura do Decky pode exigir uma migração.

## Créditos

- A ponte Bluetooth é do projeto [trevlars/switch2-controllers-linux](https://github.com/trevlars/switch2-controllers-linux). Este plugin é só uma interface para ela. Confira a licença do projeto original.

## Licença

[MIT](LICENSE)
