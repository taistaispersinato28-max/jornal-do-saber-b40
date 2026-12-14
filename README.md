# O Jornal do Saber

O Jornal do Saber é um jornal digital de divulgação científica, conhecimento e
aprendizagem. Organiza notícias em cadernos e páginas próprias, como um jornal,
e mantém uma biblioteca educativa e o Atlas em Texto como referências
permanentes. O site prioriza texto, links tradicionais e páginas leves para
celulares simples e navegadores limitados; não depende de JavaScript, imagens
pesadas, fontes externas ou menus complexos.

## Conteúdo

- Seis cadernos científicos: Astronomia e Espaço; Física e Universo; Biologia
  e Vida; Terra e Clima; Saúde e Medicina; Tecnologia e Engenharia.
- Quatro cadernos adicionais: Anime e Animação; Mangá; Nova Santa Bárbara e
  região; Londrina e região.
- Páginas próprias para notícias, com fonte, data, resumo quando disponível e
  link para a publicação original.
- Biblioteca permanente com 18 leituras educativas.
- Atlas em Texto com esquemas do Sistema Solar, ciclo da água, camadas da Terra
  e caminho da luz em um telescópio.
- Página de fontes e critérios editoriais.

## Notícias e critérios editoriais

O gerador combina buscas temáticas em RSS com o feed em português da Crunchyroll
para os cadernos de anime e mangá. Uma lista de domínios e nomes de fontes é
usada como triagem inicial, não como garantia de veracidade. Comunicados
oficiais e reportagens independentes devem ser entendidos como tipos diferentes
de fonte.

Quando disponível, o jornal usa o resumo fornecido pelo feed. Se o feed trouxer
somente a manchete, o gerador pode consultar apenas a descrição pública da
página original (metadados como `description` ou `og:description`). O trecho é
limitado; o gerador não copia a reportagem inteira nem tenta contornar
paywalls. Se não houver resumo adicional, a página informa isso e oferece o
link original sem repetir a manchete como se fosse texto da matéria.

As notícias são geradas na publicação, então o visitante recebe páginas HTML
estáticas e não precisa consultar feeds no próprio celular. A disponibilidade
depende dos feeds, da indexação e dos sites de origem. Se não houver resultados
aprovados, os cadernos continuam acessíveis e a biblioteca permanece disponível.

## Publicar no GitHub Pages

O workflow existente em `.github/workflows/publicar.yml` gera e valida o site
em atualizações da branch `main`, por execução manual e em horários agendados.
Mantenha esse fluxo se ele já publica corretamente. Em **Settings → Pages →
Build and deployment**, a origem deve estar configurada como **GitHub Actions**.

Para atualizar o repositório, envie os arquivos extraídos/individuais na branch
padrão; não envie um ZIP como substituto do conteúdo do repositório. Preserve a
pasta oculta `.github` e o workflow existente. Depois, confira a execução na
aba **Actions**. O endereço publicado não precisa mudar.

## Gerar e validar localmente

Requer Python 3.10 ou superior; o gerador utiliza apenas a biblioteca padrão.

```bash
python atualizar.py --offline --output-dir _site
python validar_site.py _site
```

Para testar a navegação com chamadas fictícias:

```bash
python atualizar.py --demo --output-dir _site
python validar_site.py _site
```

O modo de demonstração não publica notícias reais. Sem `--offline` ou `--demo`,
o gerador consulta feeds RSS:

```bash
python atualizar.py --output-dir _site
python validar_site.py _site
```

## Fontes e responsabilidade

O link de cada matéria leva à publicação original, onde o leitor pode consultar
o contexto e as informações completas. A lista de domínios é uma referência
editorial, não um selo de aprovação. Em temas de saúde, segurança, serviço
público e acontecimentos locais, confira a fonte original e procure
confirmação independente quando apropriado.
