"use client";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

export function TermsOfServiceDialog() {
  return (
    <Dialog>
      <DialogTrigger
        render={
          <button
            type="button"
            className="font-medium text-foreground underline underline-offset-2 hover:text-[#17231d]"
          />
        }
      >
        termos de serviço
      </DialogTrigger>
      <DialogContent className="max-h-[min(80vh,42rem)] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Termos de serviço</DialogTitle>
          <DialogDescription>
            Como a Jurisoft trata dados pessoais, em conformidade com a Lei
            Geral de Proteção de Dados (Lei nº 13.709/2018).
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4 text-sm leading-6 text-muted-foreground">
          <section className="space-y-1">
            <h2 className="font-medium text-foreground">1. O serviço</h2>
            <p>
              A Jurisoft é uma ferramenta de apoio para organizar contratos em
              PDF e gerar análises assistivas, com apontamentos vinculados às
              páginas do documento. O resultado não é parecer jurídico e não
              substitui a avaliação de um profissional habilitado.
            </p>
          </section>
          <section className="space-y-1">
            <h2 className="font-medium text-foreground">2. Dados tratados</h2>
            <p>Para operar a conta e o workspace, tratamos:</p>
            <ul className="list-disc space-y-1 pl-5">
              <li>
                e-mail e senha de acesso, esta armazenada de forma protegida;
              </li>
              <li>nome e identificador da organização;</li>
              <li>
                documentos enviados, o texto extraído desses arquivos e as
                análises geradas;
              </li>
              <li>
                registros técnicos de acesso e de segurança, necessários para
                autenticar a conta e investigar falhas.
              </li>
            </ul>
          </section>
          <section className="space-y-1">
            <h2 className="font-medium text-foreground">
              3. Finalidades e bases legais
            </h2>
            <p>Os dados são usados somente para:</p>
            <ul className="list-disc space-y-1 pl-5">
              <li>
                criar a conta, autenticar o acesso e prestar o serviço
                contratado (art. 7º, V, da LGPD);
              </li>
              <li>
                registrar o aceite destes termos no cadastro (art. 7º, I, da
                LGPD);
              </li>
              <li>
                proteger a plataforma, prevenir abuso e manter a operação (art.
                7º, IX, da LGPD).
              </li>
            </ul>
            <p>
              Não usamos esses dados para publicidade e não vendemos dados
              pessoais.
            </p>
          </section>
          <section className="space-y-1">
            <h2 className="font-medium text-foreground">4. Compartilhamento</h2>
            <p>
              O conteúdo necessário do contrato é enviado a um provedor de
              modelo de inteligência artificial (Google Gemini) para gerar a
              análise assistiva. Esse provedor atua como operador para essa
              finalidade. O processamento pode ocorrer fora do Brasil. Não
              compartilhamos dados com terceiros para outras finalidades, salvo
              obrigação legal ou ordem de autoridade competente.
            </p>
          </section>
          <section className="space-y-1">
            <h2 className="font-medium text-foreground">
              5. Dados de terceiros nos documentos
            </h2>
            <p>
              Contratos podem conter dados pessoais de clientes, empregados ou
              outras pessoas. Ao enviar um arquivo, você declara ter base legal
              para esse tratamento e para o compartilhamento descrito nestes
              termos.
            </p>
          </section>
          <section className="space-y-1">
            <h2 className="font-medium text-foreground">
              6. Retenção e eliminação
            </h2>
            <p>
              Mantemos os dados enquanto a conta existir e pelo tempo necessário
              para cumprir obrigação legal ou exercer direito. Contratos e
              documentos podem ser removidos no workspace. A exclusão da conta
              encerra o tratamento que depende dela, salvo guarda obrigatória.
            </p>
          </section>
          <section className="space-y-1">
            <h2 className="font-medium text-foreground">
              7. Direitos do titular
            </h2>
            <p>
              Nos termos do art. 18 da LGPD, você pode pedir confirmação de
              tratamento, acesso, correção, anonimização, bloqueio ou eliminação
              de dados desnecessários, portabilidade, informação sobre
              compartilhamentos e revogação do consentimento. Pedidos devem ser
              feitos pelo canal de contato informado pela organização
              responsável pela plataforma. A revogação não afeta tratamentos já
              realizados com base legal própria.
            </p>
          </section>
          <section className="space-y-1">
            <h2 className="font-medium text-foreground">8. Segurança</h2>
            <p>
              O acesso é restrito à conta autenticada e à organização
              correspondente. A senha não é armazenada em texto legível. Nenhum
              sistema é isento de risco; comunique qualquer uso indevido da
              conta assim que o identificar.
            </p>
          </section>
        </div>
        <DialogFooter showCloseButton />
      </DialogContent>
    </Dialog>
  );
}
