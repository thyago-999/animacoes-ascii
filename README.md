# Animações ASCII

Animações feitas em Python com letras, números e símbolos. A árvore cresce caractere por caractere, o diamante reflete a luz ao girar e a caveira se desfaz em brasas. As cenas são geradas localmente.

## Primeira animação

Use Python 3.12 ou 3.13 no Windows. Baixe os arquivos em **Code → Download ZIP**, extraia a pasta e abra o PowerShell onde está este README.

```powershell
py -m pip install -r requirements.txt
py natal.py
```

A árvore aparece acima do código que a desenha. **Espaço** pausa, **R** reinicia e **Esc** fecha. Para exportar os 20 segundos em 1080 × 1920 a 60 fps, execute `py natal.py --exportar arvore.mp4`.

## Galeria de projetos

| Cena | Como executar | Outras versões e módulos |
| --- | --- | --- |
| Sistema solar | `py solar_ascii_v2.py` | [Primeira versão](solar_ascii.py) |
| Anel de prata e diamante azul | `py joia_ascii.py` | [Brilho suave](joia_ascii_v1.py) |
| Espada flamejante | `py espada_flamejante.py` | [Código](espada_flamejante.py) |
| Jesus coroado | `py jesus_coroado_ascii.py` | [Cena base com vestes ao vento](jesus_coroado.py) |
| Natal com neve e fogos | `py natal_ascii_4k.py` | [Original](natal_ascii.py) e [realista](natal_realista_ascii.py) |
| Pinheiro com código digitado | `py natal.py` | [Luzes, neve e editor](inverno.py) |
| Trenó de Natal em ASCII | `py treno.py` | [Cenário e rena](ceunoite.py) e [editor e exportação](painel.py) |
| Galáxia espiral em ASCII | `py galaxia.py` | [Braços e estrelas](espiral.py) e [editor e exportação](painel_galaxia.py) |
| Águas-vivas neon em ASCII | `py aguas_vivas.py` | [Natação e tentáculos](oceano.py) e [editor e exportação](painel_aguas_vivas.py) |
| Sakura em ASCII | `py sakura.py` | [Copa e vento](cerejeira.py), [queda e acúmulo](folhas.py), [cenário](bosque.py) e [editor e exportação](painel_sakura.py) |
| Carpa koi em ASCII | `py koi.py` | [Natação e rastro](carpa.py), [lago](lago.py) e [editor e exportação](painel_koi.py) |
| Dragão oriental em ASCII | `py dragao.py` | [Corpo e escamas](oriental.py), [trajetória](trajetoria.py), [nuvens](cenario.py) e [editor e exportação](painel_dragao.py) |
| Caveiras | `py caveiras.py` | Gera a comparação dos três estilos em `work/caveira_estudos.png` |
| Gesto de silêncio | `py silencio_perfil.py --render` | [Mão de frente](silencio.py) e [mão de perfil](silencio_perfil.py) |

No sistema solar, use as setas para mudar a perspectiva, **+** e **-** para ajustar a velocidade, **O** para as órbitas e **L** para os nomes. Para salvar um vídeo, experimente `py solar_ascii_v2.py --export solar.mp4 --seconds 12 --fps 60`.

Na primeira execução das caveiras, o programa calcula a geometria do crânio e guarda o resultado em `work/bone_field.npy`. Use `py caveiras.py --render` para gerar os três vídeos ou `py silencio.py --render` para a primeira versão do gesto.

## Vídeos verticais com código

Para exportar o Trenó de Natal em 15 segundos, 1080 × 1920 e 60 fps, execute `py treno.py --exportar treno.mp4`.

Para exportar a galáxia espiral nos mesmos 15 segundos, 1080 × 1920 e 60 fps, execute `py galaxia.py --exportar galaxia.mp4`. A galáxia gira 37,5° durante o vídeo.

Para exportar as águas-vivas em 15 segundos, 1080 × 1920 e 60 fps, execute `py aguas_vivas.py --exportar aguas_vivas.mp4`.

Para exportar a sakura em 15 segundos, 1080 × 1920 e 60 fps, execute `py sakura.py --exportar sakura.mp4`.

Para exportar a carpa koi em 15 segundos, 1080 × 1920 e 60 fps, execute `py koi.py --exportar koi.mp4`.

Para exportar o dragão oriental em 15 segundos, 1080 × 1920 e 60 fps, execute `py dragao.py --exportar dragao.mp4`.

Execute os comandos da cena escolhida na ordem indicada, a partir da pasta do projeto. Os vídeos finais ficam em `outputs`. A pasta `work` recebe os arquivos intermediários. A composição do código usa a fonte Consolas do Windows.

| Vídeo de 30 segundos a 60 fps | Preparação | Montagem |
| --- | --- | --- |
| Sistema solar | `py render_solar_tiktok.py` | `py compor_solar_60.py` |
| Caveira | `py render_caveira_tiktok.py` | `py compor_caveira_60.py` |
| Árvore e fogos | `py gravar_codigo.py --test` e depois `py natal_tiktok.py` | `py compor_natal_60.py` |

Para a montagem de Natal em 4K, execute primeiro `py gravar_codigo.py`, depois `py natal_ascii_4k.py --export outputs/natal_ascii_4k.mp4` e por fim `py juntar_natal.py`. Reserve espaço em disco para os vídeos intermediários.
