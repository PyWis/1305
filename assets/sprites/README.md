# Sprite da generare — assets/sprites/

Metti qui i file PNG con questi nomi esatti. Finche' un file manca, il gioco
usa un segnaposto colorato, quindi resta sempre eseguibile.

| File                       | Dimensione | Soggetto                                                        |
| -------------------------- | ---------- | --------------------------------------------------------------- |
| `monk_idle.png`            | 40 x 64    | Il monaco fermo, di profilo/3-4, tonaca scura.                  |
| `monk_walk1.png`           | 40 x 64    | Monaco in camminata, frame 1.                                   |
| `monk_walk2.png`           | 40 x 64    | Monaco in camminata, frame 2.                                   |
| `monk_jump.png`            | 40 x 64    | Monaco in salto/aria.                                           |
| `janara.png`               | 44 x 56    | Creatura evocata dalle streghe (toni verde acido, inquietante). |
| `teurgia_orb.png`          | 24 x 24    | Sfera di luce dorata (proiettile sacro).                        |
| `tile_stone.png`           | 64 x 64    | Tile di pietra/marmo romano corroso, tileabile.                 |
| `background_trastevere.png`| 960 x 540  | Sfondo: vicolo di Trastevere notturno, rovine, nebbia.          |

Tutti gli sprite dei personaggi devono guardare verso DESTRA: il gioco li
specchia automaticamente per la direzione sinistra. Usa sfondo trasparente
(PNG con alpha) per personaggi, nemici, orb e tile.
