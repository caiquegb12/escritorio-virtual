# Escritório Virtual — Escritório 3D com Agentes de IA

Um escritório virtual 3D navegável direto no navegador, onde cada setor da empresa tem um agente de IA com sala própria, mesa, telão de demandas e rotina de trabalho. Você anda pelo escritório em primeira pessoa, entra nas salas, conversa com os agentes, passa demandas e acompanha o progresso até a entrega.

Projeto concebido e dirigido por **Caique Gabriel Mendes Costa**, desenvolvido com assistência de IA.

## O que tem dentro

- **Salas individuais por setor** — Diretoria, Prospecção, Financeiro, Conteúdo, Processo de Obra, Cronometro e Mercado01, cada uma com porta deslizante, placa do setor e identidade visual própria.
- **Agentes com rotina de empresa** — chegam, cumprimentam, vão para suas salas, socializam em pequenos grupos no café e na varanda, e vêm até você pedir permissão, tirar dúvidas e entregar relatórios.
- **Gestão de demandas** — tarefas persistentes por agente (Pendente / Fazendo / Entregue), progresso ao vivo, telão geral com quem está trabalhando e telão individual em cada mesa.
- **Avaliação de entregas** — ao concluir, o agente traz o resultado para você aprovar ("Está OK") ou pedir ajuste.
- **Computador do gerente** — tela cheia estilo chat, com a lista de funcionários à esquerda e a conversa de cada agente à direita, compartilhando o mesmo histórico do atendimento presencial na mesa.
- **Quadro de aprovações** — pedidos de permissão travam a tarefa até você aprovar ou rejeitar.
- **Fábrica de conteúdo** — fluxo em etapas (Pesquisador → Roteirista → Revisor → Narrador → Designer → Editor) com aprovação antes de publicar.
- **Tour guiado** — passeio narrado pelo escritório explicando o que cada agente faz.
- **Cumprimentar de volta** — a equipe te saúda na chegada e você responde; também dá para cumprimentar cada agente individualmente.

## Tecnologias

- HTML5, CSS3 e JavaScript
- WebGL (cena 3D no navegador, sem instalação)
- Python (ponte de sincronização com servidor, na pasta `servidor/`)

Funciona no computador (WASD + mouse) e no celular (joystick na tela).

## Como rodar

Abra o `index.html` em qualquer navegador moderno — é um arquivo único, sem dependências para instalar. Ou acesse a versão publicada no GitHub Pages deste repositório.

## Ponte com servidor (`servidor/`)

Programas em Python (somente biblioteca padrão) que ligam o escritório a um servidor interno: o `receber.py` recebe as tarefas criadas no escritório e grava em `tasks.json`; o `sync.py` sincroniza as tarefas para fora da rede interna via HTTPS, sem abrir portas, e apaga automaticamente tarefas entregues há mais de 30 dias.

## Autor

**Caique Gabriel Mendes Costa** — estudante de Análise e Desenvolvimento de Sistemas (UNA), Belo Horizonte, MG.
[github.com/caiquegb12](https://github.com/caiquegb12) · [linkedin.com/in/caique-gabriel-4993302ba](https://www.linkedin.com/in/caique-gabriel-4993302ba)
