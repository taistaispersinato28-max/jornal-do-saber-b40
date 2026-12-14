# O Jornal do Saber — edição leve para o Cat B40

Jornal em HTML básico, sem imagens, sem JavaScript e sem bibliotecas externas. O gerador consulta feeds RSS de buscas do Google Notícias (`pt-BR`) e aceita apenas fontes de uma lista de domínios selecionados.

## Publicação gratuita

1. Crie um repositório **público** no GitHub.
2. Envie `index.html`, `atualizar.py`, `LEIA-ME.txt` e `.github/workflows/atualizar.yml` para a raiz do repositório.
3. Em **Settings → Pages → Build and deployment → Source**, selecione **GitHub Actions**.
4. A aba **Actions** mostra a primeira publicação. O endereço será `https://USUARIO.github.io/NOME-DO-REPOSITORIO/`.

O fluxo é disparado ao enviar alterações, manualmente e de seis em seis horas. A hospedagem e os fluxos automáticos continuam sujeitos às regras e limites do GitHub. Ver `LEIA-ME.txt`.

## Testar ou gerar

- A página inicial deste pacote contém manchetes de demonstração verificadas em 14/12/2026.
- `python atualizar.py --demo --output index.html` recria a demonstração.
- `python atualizar.py --output index.html` consulta os feeds RSS e gera a edição atual (requer acesso à internet).

O código usa somente a biblioteca padrão do Python.
