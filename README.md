# Sistema de Gerenciamento de Projetos - Secretaria da Retomada

## Organização Parceira: Secretaria de Estado da Retomada – Governo de Goiás.

Este projeto é uma plataforma web desenvolvida para a Gerência em TI da Secretaria da Retomada. O objetivo principal é otimizar o fluxo de trabalho, permitindo a segregação clara entre demandas de suporte rotineiro e projetos estruturantes de infraestrutura e desenvolvimento, utilizando a metodologia ágil visual Kanban.

## Especificações Técnicas

O projeto foi construído seguindo o modelo cliente-servidor moderno, garantindo integridade e segurança:

Back-end: Python 3.10+ com Micro-framework Flask.

Banco de Dados: SQLite 3 com suporte a relacionamentos Muitos-para-Muitos e integridade referencial via FOREIGN KEYS.

Front-end: Interface dinâmica com Bootstrap 5, Jinja2 Templates e integração com a biblioteca FullCalendar via API JSON.

Segurança: Autenticação via Sessões, proteção de rotas com decorators e criptografia de senhas com pbkdf2:sha256.

## Estrutura do Projeto

Para o funcionamento correto, os arquivos devem ser organizados da seguinte forma:
```
projeto/
│
├── app.py              # Lógica principal, rotas e banco de dados
├── requirements.txt    # Dependências do projeto
├── README.md           # Documentação
│
└── templates/          # Arquivos HTML
    ├── login.html
    ├── registrar.html
    ├── projetos.html
    ├── kanban.html
    └── calendario.html
```

## Como Instalar e Rodar

Instalar as dependências:

``` bash
pip install flask werkzeug
```
Executar a aplicação:

``` bash
python app.py
```
O banco de dados banco.db será gerado automaticamente na primeira execução.

Acessar o sistema:
Abra o navegador em: http://127.0.0.1:5000

Credenciais de Administrador (Criadas automaticamente):

   * Usuário: admin

   * Senha: 123

## Destaques do Desenvolvimento

Persistência Relacional: Diferente de soluções simplificadas, o sistema utiliza um banco relacional que garante a persistência dos dados da Secretaria.

Arquitetura Muitos-para-Muitos: Gerenciamento complexo de membros tanto em nível de Projeto quanto de Tarefas.

Lógica de Estado: Movimentação dinâmica de tarefas (A Fazer → Em Andamento → Concluído) com validação de fluxo no back-end.

Integração com FullCalendar: Endpoint /api/eventos que fornece dados em tempo real para a renderização do calendário de prazos.

Cascateamento de Dados: Configuração ON DELETE CASCADE para evitar registros órfãos ao excluir projetos.

## Diferenciais de UI/UX

Dashboard em Cards: Resumo visual de membros e prazos de entrega.

Experiência Single-Page: Uso de Modais para criação e edição, evitando recarregamentos desnecessários.

Localização: Tratamento de datas via Jinja2 para o padrão brasileiro (DD/MM/AAAA) e interface totalmente em Português.

## Segurança e Autenticação

Criptografia Industrial: Nenhuma senha é salva em texto plano; utiliza-se hashing para proteger as credenciais dos servidores.

Proteção de Rotas: O uso de @login_required impede que usuários não autenticados acessem dados internos da Secretaria via URL direta.