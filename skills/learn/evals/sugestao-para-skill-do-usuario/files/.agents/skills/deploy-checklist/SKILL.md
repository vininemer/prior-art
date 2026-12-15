---
name: deploy-checklist
description: Use when the user asks to deploy, release or ship a version to production.
---

# Checklist de deploy

1. Confirme a versão e crie a tag.
2. Rode `npm test`.
3. Faça o deploy com `npm run deploy -- --env production`.
4. Avise no canal de releases.
