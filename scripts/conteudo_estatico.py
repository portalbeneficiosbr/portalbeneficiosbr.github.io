"""Conteudo original dos guias evergreen e paginas institucionais."""
from __future__ import annotations

GUIAS_EVERGREEN = [
    {
        "slug": "bolsa-familia-regras-e-valores",
        "categoria": "Bolsa Família",
        "titulo": "Bolsa Família: Regras, Valores e Como Receber",
        "meta_description": "Entenda quem tem direito ao Bolsa Família, como funciona o valor base de R$ 600, os adicionais de R$ 150 e R$ 50, a Regra de Proteção e o calendário NIS.",
        "resumo": "Guia completo com as regras de renda, composição dos valores mensais, condicionalidades de saúde e educação e como consultar o pagamento pelo CPF ou NIS.",
        "secoes": [
            {
                "titulo": "Quem tem direito ao Bolsa Família",
                "paragrafos": [
                    "A principal exigência para ingressar no Bolsa Família é que a renda mensal por pessoa da família (renda per capita) seja de até R$ 218,00. Para calcular, basta somar toda a renda mensal dos moradores da mesma casa e dividir pelo número total de pessoas.",
                    "Além do critério de renda, é obrigatório estar inscrito no Cadastro Único (CadÚnico) com os dados atualizados há menos de 24 meses. A inscrição no CadÚnico não garante entrada automática imediata, pois o Ministério do Desenvolvimento e Assistência Social (MDS) realiza a seleção mensalmente conforme a disponibilidade orçamentária."
                ],
                "itens": [
                    "Renda per capita familiar de até R$ 218,00 mensais.",
                    "Inscrição ativa e atualizada no CadÚnico (feita presencialmente no CRAS).",
                    "CPF regularizado para o responsável familiar e demais integrantes."
                ]
            },
            {
                "titulo": "Como o valor mensal é calculado",
                "paragrafos": [
                    "O programa combina um valor mínimo garantido por família com benefícios adicionais conforme a composição familiar. Por isso, famílias maiores com crianças, adolescentes ou gestantes recebem valores superiores ao piso."
                ],
                "subsecoes": [
                    {
                        "titulo": "Benefício Base e Garantia de R$ 600",
                        "texto": "O cálculo parte de R$ 142 por integrante (Benefício de Renda de Cidadania), mas nenhuma família elegível recebe menos de R$ 600 por mês graças ao Benefício Complementar."
                    },
                    {
                        "titulo": "Adicional Primeira Infância (R$ 150)",
                        "texto": "Pago para cada criança com idade entre 0 e 6 anos completos registrada corretamente no CadÚnico."
                    },
                    {
                        "titulo": "Benefício Variável Familiar (R$ 50)",
                        "texto": "Pago por cada gestante, nutriz (bebê até 6 meses) e criança ou adolescente com idade entre 7 e 18 anos incompletos."
                    }
                ]
            },
            {
                "titulo": "Condicionalidades e Regra de Proteção",
                "paragrafos": [
                    "Para manter o benefício ativo sem bloqueios, a família deve cumprir compromissos nas áreas de saúde e educação. Caso a renda familiar suba acima de R$ 218 por pessoa (até o limite de meio salário mínimo por integrante), a família entra na Regra de Proteção e continua recebendo 50% do valor por até 24 meses."
                ],
                "itens": [
                    "Frequência escolar mínima de 60% para crianças de 4 a 5 anos e de 75% para estudantes de 6 a 18 anos incompletos.",
                    "Carteira de vacinação atualizada segundo o calendário do Ministério da Saúde.",
                    "Acompanhamento nutricional para crianças menores de 7 anos e pré-natal para gestantes."
                ]
            }
        ],
        "faq": [
            {
                "pergunta": "Quem trabalha com carteira assinada pode continuar no Bolsa Família?",
                "resposta": "Sim, desde que a renda per capita permaneça dentro do limite do programa ou da Regra de Proteção (até meio salário mínimo por pessoa), que garante 50% do benefício por até 24 meses."
            },
            {
                "pergunta": "Em que dias do mês o Bolsa Família é pago?",
                "resposta": "Os depósitos acontecem nos últimos 10 dias úteis de cada mês, em ordem do dígito final do NIS (1 a 9, encerrando no 0). Em dezembro, o calendário é tradicionalmente antecipado para terminar antes do Natal."
            },
            {
                "pergunta": "Onde consultar se o benefício foi liberado ou bloqueado?",
                "resposta": "A consulta oficial e gratuita é feita pelos aplicativos Bolsa Família e Caixa Tem, pelo Portal Cidadão da Caixa ou pelo telefone 121 (Disque Social do MDS)."
            }
        ]
    },
    {
        "slug": "como-atualizar-cadunico",
        "categoria": "CadÚnico",
        "titulo": "Como Atualizar o CadÚnico Passo a Passo (Evite Bloqueios)",
        "meta_description": "Saiba quando é obrigatório atualizar o Cadastro Único, quais documentos levar ao CRAS e como evitar o bloqueio do Bolsa Família, BPC/LOAS e Tarifa Social.",
        "resumo": "Veja como consultar a validade do seu CadÚnico pelo celular, quais documentos são exigidos no CRAS e o que fazer em caso de averiguação cadastral.",
        "secoes": [
            {
                "titulo": "Quando é obrigatório atualizar o CadÚnico",
                "paragrafos": [
                    "O Cadastro Único deve ser atualizado a cada 24 meses (2 anos), mesmo que nada tenha mudado na família. Se houver qualquer alteração antes desse prazo, a atualização precisa ser feita o quanto antes para evitar bloqueios preventivos no Bolsa Família, BPC/LOAS, Auxílio Gás ou Tarifa Social de Energia."
                ],
                "itens": [
                    "Mudança de endereço ou de município.",
                    "Nascimento, falecimento, casamento ou saída de algum morador da casa.",
                    "Alteração de renda (novo emprego, demissão ou aposentadoria).",
                    "Troca de escola das crianças ou jovens da família.",
                    "Notificação de Averiguação Cadastral ou Revisão Cadastral no aplicativo."
                ]
            },
            {
                "titulo": "Como verificar se o cadastro está desatualizado",
                "paragrafos": [
                    "Antes de ir ao CRAS, você pode conferir a situação cadastral gratuitamente no aplicativo Cadastro Único (disponível para Android e iOS) ou na versão web usando sua conta Gov.br.",
                    "No painel principal, o sistema exibe um selo verde (cadastro atualizado), amarelo (próximo do vencimento) ou vermelho (desatualizado ou com pendência). A confirmação de dados sem mudanças pode ser indicada no app, mas inclusões e alterações exigem atendimento presencial."
                ]
            },
            {
                "titulo": "Documentos necessários para levar ao CRAS",
                "paragrafos": [
                    "O Responsável Familiar (preferencialmente mulher com mais de 16 anos) deve comparecer ao CRAS ou posto do CadÚnico do município levando documentos originais de todos os moradores da residência."
                ],
                "itens": [
                    "CPF ou Título de Eleitor do Responsável Familiar (CPF é indispensável para benefícios).",
                    "Documento de identidade com foto (RG ou CNH) e comprovante de residência recente.",
                    "Ao menos um documento de cada morador: CPF, certidão de nascimento ou casamento, RG ou carteira de trabalho.",
                    "Comprovante de matrícula escolar das crianças e adolescentes (quando aplicável)."
                ]
            }
        ],
        "faq": [
            {
                "pergunta": "É possível atualizar todo o CadÚnico pela internet?",
                "resposta": "Não. A primeira inscrição e qualquer mudança de renda, endereço ou composição familiar exigem atendimento presencial no CRAS. O aplicativo permite apenas consulta e confirmação quando não houve nenhuma mudança."
            },
            {
                "pergunta": "Quanto tempo demora para o benefício desbloquear após atualizar?",
                "resposta": "Após o envio dos dados pelo município, a base federal do CadÚnico leva em média de 30 a 45 dias para processar a atualização e refletir na folha de pagamento seguinte."
            },
            {
                "pergunta": "Morar sozinho dá direito ao CadÚnico e benefícios?",
                "resposta": "Sim, famílias unipessoais podem se cadastrar no CadÚnico, mas passam por verificação reforçada e assinatura de termo de responsabilidade comprovando que realmente moram sozinhas."
            }
        ]
    },
    {
        "slug": "pe-de-meia-como-funciona",
        "categoria": "Pé-de-Meia",
        "titulo": "Pé-de-Meia: Quem Tem Direito, Valores e Como Consultar",
        "meta_description": "Guia completo do programa Pé-de-Meia do MEC: entenda os incentivos de matrícula, frequência, conclusão e Enem, quem pode receber e como acompanhar no app Jornada do Estudante.",
        "resumo": "Entenda como funciona a poupança do ensino médio público, quais são os requisitos no CadÚnico e como acompanhar as parcelas no aplicativo oficial.",
        "secoes": [
            {
                "titulo": "O que é o Programa Pé-de-Meia",
                "paragrafos": [
                    "O Pé-de-Meia é um programa de incentivo financeiro-educacional criado pelo Ministério da Educação (MEC) em formato de poupança para estimular a permanência e a conclusão do ensino médio público no Brasil.",
                    "Não é necessário fazer inscrição manual: as redes públicas de ensino enviam os dados de matrícula e frequência ao MEC, que cruza automaticamente as informações com o Cadastro Único (CadÚnico)."
                ]
            },
            {
                "titulo": "Quem tem direito ao benefício",
                "paragrafos": [
                    "Podem participar estudantes matriculados no ensino médio regular da rede pública (com idade entre 14 e 24 anos) ou na Educação de Jovens e Adultos — EJA (de 19 a 24 anos), desde que pertençam a famílias inscritas no CadÚnico com renda per capita de até meio salário mínimo."
                ],
                "itens": [
                    "CPF regularizado do estudante.",
                    "Matrícula ativa no ensino médio público registrada até o prazo definido pelo MEC.",
                    "Família inscrita no CadÚnico dentro do critério de renda (com prioridade para beneficiários do Bolsa Família).",
                    "Frequência escolar mínima de 80% das horas letivas."
                ]
            },
            {
                "titulo": "Quais são os 4 tipos de incentivo pagos",
                "paragrafos": [
                    "Os depósitos são feitos automaticamente em uma conta poupança social digital aberta pela Caixa Econômica Federal no nome do próprio estudante."
                ],
                "subsecoes": [
                    {
                        "titulo": "Incentivo-Matrícula (R$ 200)",
                        "texto": "Parcela anual paga mediante confirmação da matrícula no início do ano letivo, disponível para saque imediato."
                    },
                    {
                        "titulo": "Incentivo-Frequência (9 parcelas de R$ 200)",
                        "texto": "Pago ao longo do ano letivo para estudantes que mantêm frequência mínima de 80% nas aulas, também liberado para movimentação."
                    },
                    {
                        "titulo": "Incentivo-Conclusão (R$ 1.000 por ano)",
                        "texto": "Depositado ao final de cada ano concluído com aprovação, mas fica retido na poupança e só pode ser sacado após a formatura do ensino médio."
                    },
                    {
                        "titulo": "Incentivo-Enem (R$ 200)",
                        "texto": "Parcela única adicional paga ao estudante do 3º ano que comparece aos dois dias de prova do Enem."
                    }
                ]
            }
        ],
        "faq": [
            {
                "pergunta": "Como saber se fui aprovado no Pé-de-Meia?",
                "resposta": "Basta baixar o aplicativo oficial Jornada do Estudante (MEC) e entrar com o CPF e senha Gov.br do próprio aluno. O app mostra o status da elegibilidade e o calendário de parcelas."
            },
            {
                "pergunta": "Estudante menor de 18 anos precisa de autorização para movimentar o dinheiro?",
                "resposta": "Sim. Para menores de 18 anos, o responsável legal (pai, mãe ou tutor) precisa autorizar a movimentação da conta digital pelo próprio aplicativo Caixa Tem ou em uma agência da Caixa."
            },
            {
                "pergunta": "Receber o Pé-de-Meia faz a família perder o Bolsa Família?",
                "resposta": "Não. Os valores recebidos pelo Pé-de-Meia não entram no cálculo da renda per capita familiar para o Bolsa Família."
            }
        ]
    }
]

PAGINAS_INSTITUCIONAIS = {
    "sobre.html": {
        "titulo": "Sobre o Portal Benefícios BR",
        "meta_description": "Conheça a missão editorial do Portal Benefícios BR, nossa política de independência e como selecionamos informações e ofertas.",
        "secoes": [
            {
                "titulo": "Nossa Missão",
                "paragrafos": [
                    "O Portal Benefícios BR é um projeto editorial independente criado para traduzir regras, calendários e novidades sobre benefícios sociais e direitos trabalhistas no Brasil em linguagem simples, clara e acessível no celular.",
                    "Acompanhamos diariamente fontes públicas e oficiais sobre Bolsa Família, CadÚnico, Pé-de-Meia, BPC/LOAS, Auxílio Gás, Tarifa Social de Energia, PIS/PASEP, FGTS e INSS."
                ]
            },
            {
                "titulo": "Independência e Isenção Governamental",
                "paragrafos": [
                    "Este portal é 100% independente. Não temos vínculo, parceria ou representação com o Governo Federal, Ministério do Desenvolvimento e Assistência Social (MDS), Ministério da Educação (MEC), Caixa Econômica Federal ou INSS.",
                    "Nunca solicitamos senhas, dados bancários, números de cartão, códigos por SMS ou pagamentos para liberar benefícios. Toda consulta pessoal deve ser feita exclusivamente nos aplicativos e sites oficiais (.gov.br ou caixa.gov.br)."
                ]
            },
            {
                "titulo": "Como o Portal se Mantém Gratuito",
                "paragrafos": [
                    "Para manter o conteúdo gratuito e sem poluição visual de anúncios invasivos, utilizamos links de afiliados do Mercado Livre, Shopee e TikTok Shop na seção 'Achadinhos para Economizar em Casa'. Se você clicar e comprar um produto por esses links, podemos receber uma pequena comissão da loja, sem nenhum acréscimo no valor pago por você."
                ]
            }
        ]
    },
    "politica-de-privacidade.html": {
        "titulo": "Política de Privacidade (LGPD)",
        "meta_description": "Política de Privacidade do Portal Benefícios BR em conformidade com a Lei Geral de Proteção de Dados (LGPD) e transparência sobre links de afiliados.",
        "secoes": [
            {
                "titulo": "Compromisso com a LGPD (Lei nº 13.709/2018)",
                "paragrafos": [
                    "Respeitamos a privacidade dos nossos visitantes. Este portal é estático e informativo: não exigimos cadastro, não coletamos CPF, número de NIS, senha Gov.br, telefone ou qualquer dado pessoal sensível.",
                    "As ferramentas interativas disponíveis na página inicial (Consulta de Calendário NIS e Calculadora Estimada do Bolsa Família) são executadas exclusivamente no navegador do seu dispositivo — nenhuma informação digitada nelas é enviada ou armazenada em servidores."
                ]
            },
            {
                "titulo": "Armazenamento Local e Cookies",
                "paragrafos": [
                    "Utilizamos apenas o armazenamento temporário de sessão do navegador (sessionStorage) para lembrar quando você opta por fechar a barra discreta de Oferta do Dia no celular. Não utilizamos redes de anúncios de terceiros nem rastreadores invasivos de display."
                ]
            },
            {
                "titulo": "Links de Afiliados e Sites Externos",
                "paragrafos": [
                    "Este portal é mantido por meio de programas de afiliados do Mercado Livre, Shopee e TikTok Shop. Todos os links comerciais são identificados como patrocinados (rel='sponsored'). Ao clicar nesses links ou em links para fontes oficiais de notícias, você será direcionado a sites de terceiros sujeitos às suas próprias políticas de privacidade e cookies."
                ]
            },
            {
                "titulo": "Direitos do Titular e Contato",
                "paragrafos": [
                    "Como não mantemos banco de dados com informações pessoais de visitantes, nenhum dado seu é vendido, compartilhado ou retido por nós. Dúvidas sobre privacidade ou pedidos de remoção de conteúdo podem ser encaminhados pelos canais de contato disponíveis no repositório oficial do projeto."
                ]
            }
        ]
    },
    "termos-de-uso.html": {
        "titulo": "Termos de Uso e Isenção de Responsabilidade",
        "meta_description": "Termos de uso do Portal Benefícios BR: aviso de isenção governamental, natureza educativa das calculadoras e condições sobre ofertas de afiliados.",
        "secoes": [
            {
                "titulo": "1. Natureza Informativa e Isenção Governamental",
                "paragrafos": [
                    "O Portal Benefícios BR é um site informativo independente e não possui qualquer vínculo com o Governo Federal, Caixa Econômica Federal, INSS, Dataprev ou demais órgãos públicos.",
                    "Todo o conteúdo publicado tem finalidade estritamente informativa e educativa. Embora busquemos manter os textos atualizados com base em comunicados e notícias oficiais, regras governamentais podem ser alteradas a qualquer momento por leis, decretos ou portarias."
                ]
            },
            {
                "titulo": "2. Uso das Ferramentas (Calendário e Calculadora)",
                "paragrafos": [
                    "A Calculadora Estimada do Bolsa Família e a Consulta de Calendário NIS fornecem estimativas baseadas nas regras gerais divulgadas pela Caixa e pelo MDS. A aprovação, o valor exato e a data de liberação de qualquer benefício dependem exclusivamente da análise oficial dos órgãos competentes."
                ]
            },
            {
                "titulo": "3. Ofertas e Links de Afiliados",
                "paragrafos": [
                    "As ofertas exibidas no portal são recomendações de produtos vendidos por terceiros no Mercado Livre, Shopee e TikTok Shop. Preços, descontos, frete, disponibilidade de estoque e garantia são de inteira responsabilidade das plataformas e vendedores anunciantes, podendo mudar sem aviso prévio."
                ]
            },
            {
                "titulo": "4. Segurança do Usuário",
                "paragrafos": [
                    "Jamais compartilhe senhas, códigos de verificação ou dados bancários fora dos canais oficiais do governo e dos bancos. Ao navegar neste portal, você concorda com estes termos."
                ]
            }
        ]
    }
}
