(function (deckyFrontendLib, React) {
  'use strict';
  var h = React.createElement;
  var D = deckyFrontendLib;

  var TONES = {
    ok:   { bg: 'rgba(52,199,120,0.18)',  bd: 'rgba(52,199,120,0.6)',  fg: '#6fe3a2' },
    err:  { bg: 'rgba(255,99,99,0.16)',   bd: 'rgba(255,99,99,0.6)',   fg: '#ff9a9a' },
    info: { bg: 'rgba(76,154,255,0.16)',  bd: 'rgba(76,154,255,0.6)',  fg: '#9cc6ff' },
    warn: { bg: 'rgba(245,180,60,0.16)',  bd: 'rgba(245,180,60,0.6)',  fg: '#f7cd7a' },
    off:  { bg: 'rgba(255,255,255,0.07)', bd: 'rgba(255,255,255,0.22)', fg: '#d3dae4' }
  };

  function svg(children) {
    return h('svg', {
      width: 28, height: 28, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor',
      strokeWidth: 2, strokeLinecap: 'round', strokeLinejoin: 'round', style: { flexShrink: 0 }
    }, children);
  }
  var circle = function () { return h('circle', { key: 'c', cx: 12, cy: 12, r: 10 }); };
  var ICONS = {
    ok: function () { return svg([circle(), h('path', { key: 'p', d: 'M7.5 12.5l3 3 6-7' })]); },
    err: function () { return svg([circle(), h('path', { key: 'p', d: 'M12 7v6' }), h('path', { key: 'd', d: 'M12 16.5h.01' })]); },
    warn: function () { return svg([circle(), h('path', { key: 'p', d: 'M12 7v6' }), h('path', { key: 'd', d: 'M12 16.5h.01' })]); },
    info: function () { return svg([circle(), h('path', { key: 'p', d: 'M12 11v6' }), h('path', { key: 'd', d: 'M12 7.5h.01' })]); },
    off: function () { return svg([circle(), h('path', { key: 'a', d: 'M10 9v6' }), h('path', { key: 'b', d: 'M14 9v6' })]); },
    busy: function () {
      return svg([h('path', { key: 'p', d: 'M12 3a9 9 0 0 1 9 9' },
        h('animateTransform', { attributeName: 'transform', type: 'rotate', from: '0 12 12', to: '360 12 12', dur: '1s', repeatCount: 'indefinite' }))]);
    }
  };

  function Banner(tone, icon, title, sub) {
    var t = TONES[tone];
    return h('div', {
      style: {
        display: 'flex', alignItems: 'center', gap: '12px', padding: '12px',
        borderRadius: '8px', background: t.bg, border: '1px solid ' + t.bd, color: t.fg
      }
    }, [
      ICONS[icon](),
      h('div', { key: 'tx' }, [
        h('div', { key: 't', style: { fontSize: '15px', fontWeight: 600, lineHeight: 1.3 } }, title),
        h('div', { key: 's', style: { fontSize: '12px', lineHeight: 1.4 } }, sub)
      ])
    ]);
  }

  function KV(label, value, tone) {
    return h('div', { style: { display: 'flex', justifyContent: 'space-between', fontSize: '13px', padding: '3px 0' } }, [
      h('span', { key: 'l', style: { opacity: 0.75 } }, label),
      h('span', { key: 'v', style: { fontWeight: 600, color: tone ? TONES[tone].fg : undefined } }, value)
    ]);
  }

  // Dois controles iguais têm o mesmo nome; o fim do endereço diferencia.
  function padTag(c) { return c.mac.slice(-5); }

  function padState(c) {
    return 'Conectado' + (typeof c.battery === 'number' ? ' · ' + c.battery + '%' : '');
  }

  // Conteúdo de um botão. Sem cor de texto fixa: o Steam inverte as cores no foco.
  function PadRow(chosen, title, sub, dot) {
    return h('div', { style: { display: 'flex', alignItems: 'center', gap: '10px', textAlign: 'left' } }, [
      h('div', {
        key: 'r',
        style: {
          width: '16px', height: '16px', borderRadius: '50%', border: '2px solid currentColor', flexShrink: 0,
          boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: chosen ? 1 : 0.5
        }
      }, chosen ? h('div', { style: { width: '8px', height: '8px', borderRadius: '50%', background: 'currentColor' } }) : null),
      h('div', { key: 't', style: { flex: 1, minWidth: 0 } }, [
        h('div', { key: 'n', style: { fontSize: '14px', fontWeight: 600, lineHeight: 1.3 } }, title),
        h('div', { key: 's', style: { fontSize: '11px', lineHeight: 1.3, opacity: 0.75 } }, sub)
      ]),
      dot ? h('div', { key: 'd', style: { width: '10px', height: '10px', borderRadius: '50%', background: '#34c778', flexShrink: 0 } }) : null
    ]);
  }

  function Lamp(label, on, count, ok) {
    var t = (on || count) ? TONES.ok : (ok ? TONES.info : TONES.off);
    return h('div', {
      style: {
        flex: 1, textAlign: 'center', padding: '10px 4px', borderRadius: '8px',
        background: on ? 'rgba(52,199,120,0.45)' : t.bg, border: '2px solid ' + t.bd,
        color: on ? '#fff' : t.fg, transition: 'background 80ms'
      }
    }, [
      h('div', { key: 'l', style: { fontSize: '20px', fontWeight: 700 } }, label),
      h('div', { key: 'c', style: { fontSize: '11px', opacity: 0.85 } },
        count ? (count + (count === 1 ? ' toque' : ' toques')) : 'sem sinal')
    ]);
  }

  function testVerdict(t) {
    if (!t || !t.phase) return null;
    if (t.phase === 'start') return ['info', 'Procurando o controle…'];
    if (t.phase === 'error') return ['err', 'O teste não rodou. Veja os detalhes no log.'];
    if (t.phase === 'nodevice') return ['warn', 'Controle não encontrado. Inicie a ponte e aperte um botão no controle para ele conectar.'];
    if (t.phase === 'lost') return ['warn', 'O controle desconectou durante o teste.'];
    if (!t.has_gl || !t.has_gr) return ['err', 'O controle virtual não tem GL/GR. Ligue "Botões traseiros GL/GR", pare e inicie a ponte de novo.'];
    var got = t.gl_count > 0 && t.gr_count > 0;
    if (got) return ['ok', 'GL e GR estão chegando ao Deck. Se não aparecem no Steam, o problema está no Steam, não na ponte.'];
    if (t.active) return ['info', 'Aperte GL e GR agora' + (t.seconds_left !== undefined ? ' (' + t.seconds_left + ' s)' : '') + '.'];
    if (t.gl_count || t.gr_count) return ['warn', 'Só ' + (t.gl_count ? 'GL' : 'GR') + ' chegou. Teste de novo apertando os dois.'];
    if (t.other_count) return ['err', 'Outros botões chegaram, mas GL/GR não. O controle não está mandando esses dois pela ponte.'];
    return ['warn', 'Nenhum botão chegou. Confira se o controle está conectado e teste de novo.'];
  }

  function makeContent(api) {
    var call = async function (name, args) {
      try {
        if (!api || typeof api.callPluginMethod !== 'function') {
          return { error: 'API do Decky sem callPluginMethod (loader incompatível)' };
        }
        var r = await api.callPluginMethod(name, args || {});
        if (r && r.success) return r.result;
        return { error: name + ': ' + String(r && r.result) };
      } catch (e) {
        return { error: name + ': ' + String(e) };
      }
    };

    return function Content() {
      var st = React.useState(null);
      var s = st[0], setS = st[1];
      var ds = React.useState('');
      var down = ds[0], setDown = ds[1];
      var ps = React.useState(false);
      var pending = ps[0], setPending = ps[1];
      var ls = React.useState(false);
      var showLog = ls[0], setShowLog = ls[1];
      var lg = React.useState('');
      var logText = lg[0], setLogText = lg[1];
      var cs = React.useState(false);
      var confirmUn = cs[0], setConfirmUn = cs[1];
      var ts = React.useState(null);
      var test = ts[0], setTest = ts[1];

      var testing = !!(test && test.active);
      React.useEffect(function () {
        if (!testing) return undefined;
        var alive = true;
        var tick = async function () {
          var r = await call('get_button_test');
          if (alive && r && !r.error) setTest(r);
        };
        var t = setInterval(tick, 150);
        return function () { alive = false; clearInterval(t); };
      }, [testing]);

      React.useEffect(function () {
        return function () { call('stop_button_test'); };
      }, []);

      var startTest = async function () {
        setTest({ active: true, phase: 'start' });
        var r = await call('start_button_test');
        if (r && (r.error || r.ok === false)) setTest({ active: false, phase: 'error' });
      };

      React.useEffect(function () {
        var alive = true;
        var tick = async function () {
          var r = await call('get_status');
          if (!alive) return;
          if (r && r.error) { setDown(r.error); }
          else { setDown(''); setS(r); }
        };
        tick();
        var t = setInterval(tick, 2000);
        return function () { alive = false; clearInterval(t); };
      }, []);

      React.useEffect(function () {
        if (!showLog) return undefined;
        var alive = true;
        var tick = async function () {
          var r = await call('get_log');
          if (alive && r && !r.error) setLogText(r.log || '');
        };
        tick();
        var t = setInterval(tick, 2000);
        return function () { alive = false; clearInterval(t); };
      }, [showLog]);

      var act = async function (name, args) {
        setPending(true);
        await call(name, args);
        setPending(false);
      };

      var d = s || {};
      var busy = !!d.busy || pending;

      var pads = d.controllers || [];
      var live = pads.filter(function (c) { return c.connected; });
      // Com um só controle pareado, ele é o escolhido.
      var chosen = d.selected || (pads.length === 1 ? pads[0].mac : '');
      var target = pads.filter(function (c) { return c.mac === chosen; })[0];

      var banner;
      if (down) banner = Banner('err', 'err', 'Plugin sem resposta', down);
      else if (!s) banner = Banner('info', 'busy', 'Carregando…', 'Consultando o plugin.');
      else if (d.busy_kind === 'install') banner = Banner('info', 'busy', 'Instalando…', 'Pode levar alguns minutos.');
      else if (d.busy_kind === 'pair') banner = Banner('info', 'busy', 'Pareando…', 'Segure SYNC no controle até as luzes varrerem.');
      else if (d.error) banner = Banner('err', 'err', 'Algo deu errado', d.error);
      else if (!d.installed) banner = Banner('off', 'off', 'Falta instalar', 'Instale a ponte para usar o controle.');
      else if (!d.paired) banner = Banner('warn', 'warn', 'Falta parear o controle', 'Segure SYNC no controle e toque em parear.');
      else if (!d.running) banner = Banner('off', 'off', 'Ponte parada', 'Inicie a ponte para usar o controle.');
      else if (live.length) banner = Banner('ok', 'ok', 'Controle conectado', live.map(function (c) { return c.name + ' (' + padTag(c) + ')'; }).join(', '));
      else if (d.cable) banner = Banner('info', 'info', 'Controle ligado por cabo', 'Pelo cabo ele não passa pela ponte. Tire o cabo para usar o Bluetooth.');
      else banner = Banner('info', 'info', 'Esperando o controle', 'Aperte um botão ' + (target ? 'no ' + target.name + ' (' + padTag(target) + ').' : 'em um dos controles.'));

      var row = function (children, key) { return h(D.PanelSectionRow, { key: key }, children); };
      var btn = function (label, fn, key, disabled) {
        return row(h(D.ButtonItem, { layout: 'below', onClick: fn, disabled: disabled === undefined ? busy : disabled }, label), key);
      };

      var items = [row(banner, 'banner')];

      if (s && !down) {
        if (d.error && !d.busy) {
          var retry = function () {
            if (d.error_kind === 'pair') act('pair');
            else if (d.error_kind === 'run') act('start');
            else act('install');
          };
          items.push(btn('Tentar de novo', retry, 'retry'));
          items.push(btn(showLog ? 'Ocultar detalhes' : 'Ver detalhes', function () { setShowLog(!showLog); }, 'details', false));
          if (showLog) {
            items.push(row(h('div', {
              style: { fontSize: '10px', whiteSpace: 'pre-wrap', fontFamily: 'monospace', maxHeight: '170px', overflow: 'hidden', opacity: 0.8 }
            }, (logText || '(sem detalhes)').split('\n').slice(-14).join('\n')), 'log'));
          }
        }

        if (!d.installed) {
          if (!d.error) items.push(btn('Instalar ponte', function () { act('install'); }, 'install'));
        } else {
          items.push(row(h('div', null, [
            h('div', { key: 'a' }, KV('Ponte', d.running ? 'Ativa' : 'Parada', d.running ? 'ok' : undefined)),
            h('div', { key: 'b' }, KV('Controle', !d.paired ? 'Não pareado' : (live.length ? live.map(padState).join(', ') : (d.cable ? 'Por cabo' : 'Não conectado')),
              !d.paired ? 'warn' : (live.length ? 'ok' : undefined)))
          ]), 'kv'));

          if (pads.length) {
            var choose = function (mac) {
              if (mac === chosen) return;
              setS(Object.assign({}, s, { selected: mac }));
              act('set_controller', { mac: mac });
            };
            items.push(row(h('div', { style: { fontSize: '13px', fontWeight: 600, paddingTop: '4px' } },
              pads.length > 1 ? 'Qual controle usar na ponte' : 'Controle da ponte'), 'padsTitle'));
            pads.forEach(function (c) {
              var sub = c.connected ? padState(c)
                : (chosen && c.mac !== chosen) ? 'Pareado, fora da ponte'
                : (d.cable && pads.length === 1) ? 'Por cabo, fora da ponte'
                : (d.running && !live.length) ? 'Desconectado. Aperte um botão nele' : 'Pareado, desconectado';
              items.push(btn(PadRow(c.mac === chosen, c.name + ' (' + padTag(c) + ')', sub, c.connected),
                function () { choose(c.mac); }, 'pad-' + c.mac));
            });
            if (pads.length > 1) {
              items.push(btn(PadRow(!chosen, 'Qualquer um', 'Usa o primeiro que conectar', false),
                function () { choose(''); }, 'pad-any'));
            }
          }

          if (!d.paired) {
            items.push(btn('Parear controle', function () { act('pair'); }, 'pair'));
          } else {
            items.push(btn(d.running ? 'Parar ponte' : 'Iniciar ponte',
              function () { act(d.running ? 'stop' : 'start'); }, 'toggle'));
            items.push(btn('Parear outro controle', function () { act('pair'); }, 'pair'));
          }

          items.push(row(h(D.ToggleField, {
            label: 'Iniciar com o Deck',
            checked: !!d.autostart,
            onChange: function (v) {
              call('set_autostart', { value: v });
              setS(Object.assign({}, s, { autostart: v }));
            }
          }), 'auto'));

          items.push(row(h(D.ToggleField, {
            label: 'Botões traseiros GL/GR',
            description: 'Aparecem no Steam como botões traseiros (paddles) do controle. Mapeie e crie macros na configuração de controle do jogo.',
            checked: d.back_buttons !== false,
            disabled: busy,
            onChange: function (v) {
              setS(Object.assign({}, s, { back_buttons: v }));
              act('set_back_buttons', { value: v });
            }
          }), 'back'));

          items.push(btn(testing ? 'Testando GL/GR…' : 'Testar GL/GR', startTest, 'test', busy || testing));
          if (test && test.phase) {
            var v = testVerdict(test);
            var ready = test.has_gl && test.has_gr;
            items.push(row(h('div', null, [
              h('div', { key: 'lamps', style: { display: 'flex', gap: '8px' } }, [
                h('div', { key: 'gl', style: { flex: 1, display: 'flex' } }, Lamp('GL', !!test.gl, test.gl_count || 0, ready)),
                h('div', { key: 'gr', style: { flex: 1, display: 'flex' } }, Lamp('GR', !!test.gr, test.gr_count || 0, ready))
              ]),
              test.last ? h('div', { key: 'last', style: { fontSize: '12px', opacity: 0.8, marginTop: '6px' } }, 'Último botão: ' + test.last) : null,
              v ? h('div', { key: 'v', style: { fontSize: '12px', marginTop: '6px', color: TONES[v[0]].fg } }, v[1]) : null
            ]), 'testres'));
          }

          items.push(btn('Atualizar',function () { act('install'); }, 'update'));
          items.push(btn(confirmUn ? 'Toque de novo para desinstalar' : 'Desinstalar', function () {
            if (!confirmUn) {
              setConfirmUn(true);
              setTimeout(function () { setConfirmUn(false); }, 4000);
            } else {
              setConfirmUn(false);
              act('uninstall');
            }
          }, 'uninstall'));
        }
      }

      return h(D.PanelSection, { title: 'Switch 2 Pro BT' }, items);
    };
  }

  var index = D.definePlugin(function (serverApi) {
    return {
      title: h('div', { className: D.staticClasses.Title }, 'Switch 2 Pro BT'),
      content: h(makeContent(serverApi)),
      icon: h('svg', { width: '1em', height: '1em', viewBox: '0 0 24 24', fill: 'currentColor' },
        h('path', { d: 'M7 6h10a5 5 0 0 1 5 5v2a4 4 0 0 1-7 2.6L13.6 14h-3.2L9 15.6A4 4 0 0 1 2 13v-2a5 5 0 0 1 5-5zM7 9v1H6v2h1v1h2v-1h1v-2H9V9H7zm9 1a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm2 2a1 1 0 1 0 0 2 1 1 0 0 0 0-2z' })),
      onDismount: function () {}
    };
  });

  return index;
})(DFL, SP_REACT);
