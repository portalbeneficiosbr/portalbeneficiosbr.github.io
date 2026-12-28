# Portal Benefícios BR

Portal estático gratuito (GitHub Pages) sobre **Benefícios Sociais e Direitos Trabalhistas no Brasil** (Bolsa Família, CadÚnico, Pé-de-Meia, BPC/LOAS, Auxílio Gás, Tarifa Social, PIS/PASEP, FGTS e INSS), com monetização 100% focada em links de afiliados (**Mercado Livre, Shopee e TikTok Shop**).

> **Aviso Legal:** Portal informativo independente. Não possui vínculo com o Governo Federal, Caixa Econômica Federal ou INSS.

---

## Arquitetura Híbrida

- **Nuvem (GitHub Actions — 07:00 Brasília):** coleta notícias oficiais (Agência Brasil EBC + Google News RSS), reescreve com `gemini-2.5-flash` (com fallback seguro caso a API esteja ausente/indisponível), gera páginas individuais otimizadas para SEO e publica automaticamente em `docs/`.
- **Local (Windows + Playwright — 08:30 Brasília):** audita links/preços, rotaciona produtos afiliados com imagens reais convertidas em `.webp` (≤ 400px), exporta `pauta_redes.json`, espelha dados no Google Drive (`C:\Users\Usuario\Meu Drive\portal-beneficios-br\data`) e sincroniza com o GitHub.

---

## 4 Passos Finais para Colocar no Ar

### 1. Subir `C:\portal-beneficios-br` para o GitHub
Crie um repositório **público** no GitHub chamado `portal-beneficios-br` e rode no PowerShell dentro da pasta do projeto:

```powershell
cd C:\portal-beneficios-br
git remote add origin https://github.com/SEU_USUARIO/portal-beneficios-br.git
git add .
git commit -m "feat: versao inicial do Portal Beneficios BR"
git push -u origin main
```

*(Atualize também `SITE_URL=https://SEU_USUARIO.github.io/portal-beneficios-br` no arquivo `.env` local.)*

### 2. Adicionar `GEMINI_API_KEY` no GitHub Actions
1. Gere sua chave gratuita no [Google AI Studio](https://aistudio.google.com/).
2. No repositório do GitHub, acesse **Settings → Secrets and variables → Actions → New repository secret**.
3. Cadastre o segredo `GEMINI_API_KEY` com o valor da sua chave.
4. Em **Settings → Actions → General → Workflow permissions**, marque **Read and write permissions** e salve.

### 3. Ativar o GitHub Pages na branch `main` pasta `/docs`
1. No repositório, acesse **Settings → Pages**.
2. Em **Build and deployment → Source**, escolha **Deploy from a branch**.
3. Selecione a branch **`main`** e a pasta **`/docs`**, depois clique em **Save**.

### 4. Fazer o login inicial de afiliados e agendar no Windows
No PowerShell:

```powershell
cd C:\portal-beneficios-br
.\venv\Scripts\python.exe scripts\curador_ofertas.py --login
```

Faça login no **Mercado Livre**, **Shopee Afiliados** e **TikTok Shop** no navegador aberto (as sessões ficam salvas em `browser_profile/`, fora do Git). Depois, agende a execução automática diária às **08:30**:

```powershell
powershell -ExecutionPolicy Bypass -File C:\portal-beneficios-br\scripts\agendar_windows.ps1
```

---

## Comandos Úteis

- **Atualizar notícias e gerar `docs/` manualmente:**
  ```powershell
  .\venv\Scripts\python.exe scripts\atualizar_site.py
  ```
- **Apenas reconstruir o HTML/sitemap após editar `ofertas.json`:**
  ```powershell
  .\venv\Scripts\python.exe scripts\atualizar_site.py --apenas-render
  ```
- **Rodar curadoria de ofertas manualmente:**
  ```powershell
  .\venv\Scripts\python.exe scripts\curador_ofertas.py
  ```
- **Priorizar ofertas manuais via Google Drive:** crie o arquivo `C:\Users\Usuario\Meu Drive\portal-beneficios-br\data\ofertas_manuais.json` seguindo o mesmo formato de `data/ofertas.json` (incluindo opcionalmente `"imagem_url"`).
