# O Jornal do Saber

Jornal digital de divulgação científica e aprendizagem, organizado em cadernos,
matérias individuais, biblioteca permanente e Atlas em Texto. O site prioriza
texto, links comuns e páginas leves: não depende de JavaScript, imagens,
bibliotecas externas ou fontes remotas.

## Conteúdo

- Capa e seis cadernos: Astronomia e Espaço; Física e Universo; Biologia e
  Vida; Terra e Clima; Saúde e Medicina; Tecnologia e Engenharia.
- Páginas próprias para notícias, com fonte, data, resumo e link para a
  publicação original.
- Biblioteca com 18 leituras educativas permanentes.
- Atlas em Texto com esquemas do Sistema Solar, ciclo da água, camadas da Terra
  e caminho da luz em um telescópio.
- Página de fontes e critérios editoriais.

## Publicar no GitHub Pages

1. Envie os arquivos do repositório para a branch padrão.
2. Em **Settings → Pages → Build and deployment**, selecione **GitHub Actions**
   como fonte.
3. Na aba **Actions**, execute manualmente **Atualizar e publicar O Jornal do
   Saber** para a primeira publicação, se necessário.

O fluxo gera e valida o site a cada alteração na branch `main`, quando iniciado
manualmente e em horários agendados. A agenda pode atrasar conforme a
disponibilidade do GitHub e dos feeds externos. O endereço será semelhante a
`https://SEU-USUARIO.github.io/NOME-DO-REPOSITORIO/`.

## Gerar localmente

Requer Python 3.10 ou superior; não há dependências externas.

```bash
python atualizar.py --offline --output-dir _site
python validar_site.py _site
```

Para testar a navegação com chamadas fictícias, use `--demo`. A edição normal
consulta feeds RSS temáticos em português brasileiro:

```bash
python atualizar.py --output-dir _site
```

## Critério editorial

O gerador faz uma triagem inicial por domínio ou nome da fonte; essa lista não
é um selo de infalibilidade. As páginas de notícia reproduzem somente o título
e o resumo disponibilizados pelo feed, acrescentam contexto de leitura e
apontam para a publicação original. O jornal não republica reportagens
completas. Quando os feeds falham ou não há resultados aprovados, os cadernos
continuam disponíveis e a biblioteca permanece acessível.

## Acessibilidade e compatibilidade

O HTML simples, sem scripts ou recursos externos, reduz o peso e facilita o
uso em telas pequenas e navegadores limitados. Isso não garante compatibilidade
com todo aparelho ou firmware; teste o endereço no dispositivo de destino.
