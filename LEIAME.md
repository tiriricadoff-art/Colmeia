# 🐝 Colmeia: central de perfis automáticos

A Colmeia administra vários perfis, cada um com o seu nicho. De hora em hora ela confere quais perfis têm postagem marcada e, para cada um:

1. **busca conteúdo:** notícias no Google Notícias ou ofertas reais da Shopee (bem avaliadas e muito vendidas);
2. **escreve o roteiro e a legenda** com o Claude, sem inventar nada;
3. **narra com voz neural** em português (grátis);
4. **cria uma trilha original** para cada vídeo, sem direitos autorais;
5. **monta o Reel** em 1080x1920, com animações, a foto real do produto e o preço real;
6. **mixa o áudio** no padrão das redes: a música abaixa quando a voz fala, volume a -14 LUFS e AAC a 192 kbps;
7. **publica no Instagram** com a capa escolhida no melhor momento do vídeo;
8. **guarda o vídeo para o TikTok:** você baixa e posta pelo painel;
9. **atualiza o painel** e a página de "link na bio" de cada perfil.

Tudo roda **de graça**: no GitHub Actions (os robôs) e no GitHub Pages (o painel e as páginas).

---

## Perfis que já vêm prontos

| Ficha | Perfil | Nicho | Horários |
|---|---|---|---|
| `perfis/radar.json` | Radar Itaberaba | notícias locais | 8 vezes por dia |
| `perfis/beleza.json` | Beleza Baratinha | achadinhos de beleza | 11h, 15h e 20h |
| `perfis/casa.json` | Casa Esperta | achados de casa e cozinha | 10h, 14h e 19h |
| `perfis/bichos.json` | Adivinha o Bicho! | infantil (YouTube Shorts) | gera às 6h, 11h, 16h e 18h, para postar às 7h, 12h, 17h e 19h |

Os nomes e @ de Beleza e Casa são sugestões. Crie as contas com os nomes que estiverem livres e atualize `nome` e `arroba` na ficha.

---

## Configuração (uma vez só, no computador)

### 1. Contas no Instagram
Crie as contas de cada perfil e mude todas para **conta profissional** (Configurações → Tipo de conta). O @radaritaberaba já está pronto.

### 2. Chaves do Instagram (um app para todos os perfis)
1. Entre em **developers.facebook.com** → **Meus apps → Criar app** → caso de uso **Gerenciar mensagens e conteúdo no Instagram**.
2. Em **Configuração da API com login do Instagram**, clique em **Adicionar conta** para **cada** perfil.
3. Para cada conta, clique em **Gerar token** e anote o token e o ID.

### 3. Afiliado da Shopee (perfis de ofertas)
1. Cadastre-se no **Programa de Afiliados da Shopee** (affiliate.shopee.com.br) e espere a aprovação.
2. No portal de afiliados, abra a área **Open API** e peça o seu **App ID** e a **Secret**.
3. Sem essas chaves, os perfis de ofertas ficam parados. O Radar funciona normalmente.

### 4. Chave de IA (escolha uma)
- **Grátis: Gemini.** Entre em **aistudio.google.com/apikey** com a sua conta Google, toque em **Create API key** e salve como o segredo `GEMINI_API_KEY`. O plano gratuito tem limites diários, mas é o suficiente para a Colmeia.
- **Pago: Claude.** Em **console.anthropic.com**, coloque créditos e crie uma **API key**. Salve como `ANTHROPIC_API_KEY`.
- Se as duas existirem, a Colmeia usa o Claude e, quando ele falha, o Gemini.

### 5. GitHub
1. Crie um repositório **público** chamado `colmeia` e envie **todos** os arquivos desta pasta, incluindo a pasta oculta `.github`.
2. Em **Settings → Secrets and variables → Actions**, crie estes segredos:

| Segredo | O que é |
|---|---|
| `GEMINI_API_KEY` (grátis) ou `ANTHROPIC_API_KEY` | chave de IA |
| `SHOPEE_APP_ID` / `SHOPEE_SECRET` | chaves da Open API da Shopee |
| `IG_TOKEN_RADAR` / `IG_USER_ID_RADAR` | token e ID do Radar |
| `IG_TOKEN_BELEZA` / `IG_USER_ID_BELEZA` | token e ID do Beleza |
| `IG_TOKEN_CASA` / `IG_USER_ID_CASA` | token e ID do Casa |

O padrão é sempre `IG_TOKEN_` e `IG_USER_ID_` seguidos do `id` da ficha, em maiúsculas.

3. Ative o painel: **Settings → Pages → Deploy from a branch → main → /docs → Save**.
   - Painel: `https://SEU-USUARIO.github.io/colmeia/`
   - Link da bio do Beleza: `https://SEU-USUARIO.github.io/colmeia/beleza/`, que vai na bio do Instagram
   - Link da bio do Casa: `https://SEU-USUARIO.github.io/colmeia/casa/`
4. Primeiro teste: **Actions → Colmeia → Run workflow**. Dá para escolher um perfil só, por exemplo `beleza`.

---

## No dia a dia
- **Painel:** abra o link do painel no celular para ver os posts de hoje e da semana, as capas, os erros e os botões de cada perfil.
- **TikTok:** em cada perfil, abra "Vídeos para o TikTok", toque em **Baixar** e em **Copiar legenda**, e poste pelo app. O TikTok só libera a postagem automática para apps que passam por uma auditoria; quando isso acontecer, dá para ligar.
- **Pausar um perfil:** no painel, toque em "Pausar / editar ficha" e troque `"ativo": true` por `"ativo": false`.
- **Mudar horários, cores, voz ou palavras buscadas:** é só editar a ficha do perfil.

## Criar um perfil novo (sem programar)
1. Copie uma ficha parecida, por exemplo `beleza.json` → `pets.json`.
2. Troque `id`, `nome`, `arroba`, `nicho`, `palavras`, `cores`, `horarios` e `hashtags`.
3. Crie os segredos `IG_TOKEN_PETS` e `IG_USER_ID_PETS`.
4. Em `.github/workflows/colmeia.yml`, junto das outras, acrescente as duas linhas:
   `IG_TOKEN_PETS: ${{ secrets.IG_TOKEN_PETS }}` e `IG_USER_ID_PETS: ${{ secrets.IG_USER_ID_PETS }}`.

Vozes disponíveis: `pt-BR-FranciscaNeural` (feminina) e `pt-BR-AntonioNeural` (masculina).
Estilos de música: `noticia`, `beleza`, `casa` e `historia`.

## Regras que a Colmeia segue sozinha
- Não copia foto, vídeo nem texto de outras páginas. Notícias são reescritas e sempre citam a fonte.
- Não inventa benefícios de produto: os destaques do vídeo são **dados reais** (nota, vendidos, desconto).
- Toda oferta leva **#publi** e o aviso de link de afiliado.
- Não repete o mesmo produto por 21 dias, nem a mesma notícia vinda de outra fonte.

## Se algo der errado
- Os erros aparecem no painel e no e-mail que o GitHub manda quando uma rodada falha.
- **Token do Instagram vencido:** a Colmeia renova os tokens uma vez por dia. Se mesmo assim der erro, gere outro token e atualize o segredo.
- **Vídeo sem voz:** o serviço de voz falhou nessa rodada, e o vídeo sai só com música. Na rodada seguinte ele tenta de novo.
