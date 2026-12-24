"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Building2,
  FileCheck2,
  FileText,
  LogOut,
  Pencil,
  Plus,
  ShieldCheck,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { PdfViewer } from "@/components/pdf-viewer";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  type Analysis,
  api,
  type Contract,
  type Document,
  getToken,
} from "@/lib/api";

export function WorkspaceClient() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [organizationId, setOrganizationId] = useState<string | null>(null);
  const [contractId, setContractId] = useState<string | null>(null);
  const [documentBlob, setDocumentBlob] = useState<Blob | null>(null);
  const [organizationName, setOrganizationName] = useState("");
  const [organizationSlug, setOrganizationSlug] = useState("");
  const [error, setError] = useState<string | null>(null);

  const [createContractOpen, setCreateContractOpen] = useState(false);
  const [newContractTitle, setNewContractTitle] = useState("");
  const [createContractError, setCreateContractError] = useState<string | null>(
    null,
  );

  const [editingContract, setEditingContract] = useState<Contract | null>(null);
  const [editContractTitle, setEditContractTitle] = useState("");
  const [editContractError, setEditContractError] = useState<string | null>(
    null,
  );

  const [deletingContract, setDeletingContract] = useState<Contract | null>(
    null,
  );
  const [deleteContractError, setDeleteContractError] = useState<string | null>(
    null,
  );

  const [deletingDocument, setDeletingDocument] = useState<Document | null>(
    null,
  );
  const [deleteDocumentError, setDeleteDocumentError] = useState<string | null>(
    null,
  );

  useEffect(() => {
    if (!getToken()) router.replace("/login");
  }, [router]);

  const organizationsQuery = useQuery({
    queryKey: ["organizations"],
    queryFn: api.organizations,
  });
  useEffect(() => {
    if (!organizationId && organizationsQuery.data?.length)
      setOrganizationId(organizationsQuery.data[0].id);
  }, [organizationsQuery.data, organizationId]);

  const contractsQuery = useQuery({
    queryKey: ["contracts", organizationId],
    queryFn: () => api.contracts(organizationId as string),
    enabled: Boolean(organizationId),
  });
  useEffect(() => {
    if (!contractId && contractsQuery.data?.length)
      setContractId(contractsQuery.data[0].id);
  }, [contractsQuery.data, contractId]);

  const documentsQuery = useQuery({
    queryKey: ["documents", organizationId, contractId],
    queryFn: () =>
      api.documents(organizationId as string, contractId as string),
    enabled: Boolean(organizationId && contractId),
  });

  const createOrganization = useMutation({
    mutationFn: () =>
      api.createOrganization(organizationName, organizationSlug),
    onSuccess: (organization) => {
      setOrganizationId(organization.id);
      setOrganizationName("");
      setOrganizationSlug("");
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
    },
    onError: (caught) => {
      setError(
        caught instanceof Error
          ? caught.message
          : "Não foi possível criar a organização.",
      );
    },
  });

  const createContract = useMutation({
    mutationFn: (title: string) =>
      api.createContract(organizationId as string, title),
    onSuccess: (contract) => {
      setContractId(contract.id);
      setDocumentBlob(null);
      setNewContractTitle("");
      setCreateContractError(null);
      setCreateContractOpen(false);
      setError(null);
      queryClient.invalidateQueries({
        queryKey: ["contracts", organizationId],
      });
    },
    onError: (caught) => {
      setCreateContractError(
        caught instanceof Error
          ? caught.message
          : "Não foi possível criar o contrato.",
      );
    },
  });

  const updateContract = useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) =>
      api.updateContract(organizationId as string, id, title),
    onSuccess: (updated) => {
      queryClient.setQueryData<Contract[]>(
        ["contracts", organizationId],
        (current) =>
          current?.map((contract) =>
            contract.id === updated.id ? updated : contract,
          ),
      );
      queryClient.invalidateQueries({
        queryKey: ["contracts", organizationId],
      });
      setEditingContract(null);
      setEditContractTitle("");
      setEditContractError(null);
      setError(null);
    },
    onError: (caught) => {
      setEditContractError(
        caught instanceof Error
          ? caught.message
          : "Não foi possível atualizar o contrato.",
      );
    },
  });

  const deleteContract = useMutation({
    mutationFn: (id: string) =>
      api.deleteContract(organizationId as string, id),
    onSuccess: (_, deletedId) => {
      const remaining =
        queryClient
          .getQueryData<Contract[]>(["contracts", organizationId])
          ?.filter((contract) => contract.id !== deletedId) ?? [];
      queryClient.setQueryData<Contract[]>(
        ["contracts", organizationId],
        remaining,
      );
      queryClient.removeQueries({
        queryKey: ["documents", organizationId, deletedId],
      });
      queryClient.invalidateQueries({
        queryKey: ["contracts", organizationId],
      });
      if (contractId === deletedId) {
        setContractId(remaining[0]?.id ?? null);
        setDocumentBlob(null);
      }
      setDeletingContract(null);
      setDeleteContractError(null);
      setError(null);
    },
    onError: (caught) => {
      setDeleteContractError(
        caught instanceof Error
          ? caught.message
          : "Não foi possível remover o contrato.",
      );
    },
  });

  const uploadDocument = useMutation({
    mutationFn: (file: File) =>
      api.uploadDocument(organizationId as string, contractId as string, file),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({
        queryKey: ["documents", organizationId, contractId],
      });
    },
    onError: (caught) => {
      setError(
        caught instanceof Error
          ? caught.message
          : "Não foi possível enviar o PDF.",
      );
    },
  });

  const extractDocument = useMutation({
    mutationFn: (documentId: string) =>
      api.extractDocument(
        organizationId as string,
        contractId as string,
        documentId,
      ),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({
        queryKey: ["documents", organizationId, contractId],
      });
    },
    onError: (caught) => {
      setError(
        caught instanceof Error
          ? caught.message
          : "Não foi possível extrair o texto do PDF.",
      );
    },
  });

  const deleteDocument = useMutation({
    mutationFn: (documentId: string) =>
      api.deleteDocument(
        organizationId as string,
        contractId as string,
        documentId,
      ),
    onSuccess: (_, deletedDocumentId) => {
      const remaining =
        queryClient
          .getQueryData<Document[]>(["documents", organizationId, contractId])
          ?.filter((document) => document.id !== deletedDocumentId) ?? [];
      queryClient.setQueryData<Document[]>(
        ["documents", organizationId, contractId],
        remaining,
      );
      queryClient.invalidateQueries({
        queryKey: ["documents", organizationId, contractId],
      });
      if (remaining.length === 0) {
        setDocumentBlob(null);
      }
      setDeletingDocument(null);
      setDeleteDocumentError(null);
      setError(null);
    },
    onError: (caught) => {
      setDeleteDocumentError(
        caught instanceof Error
          ? caught.message
          : "Não foi possível remover o PDF.",
      );
    },
  });

  const createAnalysis = useMutation({
    mutationFn: () => {
      if (!organizationId || !contractId) {
        throw new Error(
          "Selecione uma organização e um contrato antes de analisar.",
        );
      }
      return api.createAnalysis(organizationId, contractId);
    },
    onError: (caught) => {
      setError(
        caught instanceof Error
          ? caught.message
          : "Não foi possível iniciar a análise.",
      );
    },
  });

  useEffect(() => {
    createAnalysis.reset();
  }, [organizationId, contractId]);

  const analysisId = createAnalysis.data?.id;
  const analysisQuery = useQuery<Analysis>({
    queryKey: ["analysis", organizationId, contractId, analysisId],
    queryFn: () =>
      api.getAnalysis(
        organizationId as string,
        contractId as string,
        analysisId as string,
      ),
    enabled: Boolean(organizationId && contractId && analysisId),
    refetchInterval: (query) =>
      query.state.data?.status === "queued" ||
      query.state.data?.status === "processing"
        ? 2000
        : false,
  });
  const jobsQuery = useQuery({
    queryKey: ["jobs", organizationId, contractId, analysisId],
    queryFn: () =>
      api.jobs(
        organizationId as string,
        contractId as string,
        analysisId as string,
      ),
    enabled: Boolean(organizationId && contractId && analysisId),
    refetchInterval: 2000,
  });
  const reportQuery = useQuery({
    queryKey: ["report", organizationId, contractId, analysisId],
    queryFn: () =>
      api.getReport(
        organizationId as string,
        contractId as string,
        analysisId as string,
      ),
    enabled:
      Boolean(organizationId && contractId && analysisId) &&
      analysisQuery.data?.status !== "queued" &&
      analysisQuery.data?.status !== "processing",
    refetchInterval: (query) =>
      query.state.data?.analysis.status === "queued" ||
      query.state.data?.analysis.status === "processing"
        ? 2000
        : false,
  });

  useEffect(() => {
    const document = documentsQuery.data?.[0];
    if (!document || !organizationId || !contractId) {
      setDocumentBlob(null);
      return;
    }
    let cancelled = false;
    api
      .downloadDocument(organizationId, contractId, document.id)
      .then((blob) => {
        if (!cancelled) setDocumentBlob(blob);
      })
      .catch((caught) => {
        if (!cancelled) {
          setDocumentBlob(null);
          setError(
            caught instanceof Error
              ? caught.message
              : "Não foi possível abrir o documento.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [documentsQuery.data, organizationId, contractId]);

  function openCreateContractDialog() {
    setNewContractTitle("");
    setCreateContractError(null);
    setCreateContractOpen(true);
  }

  function openEditContractDialog(contract: Contract) {
    setEditingContract(contract);
    setEditContractTitle(contract.title);
    setEditContractError(null);
  }

  function openDeleteContractDialog(contract: Contract) {
    setDeletingContract(contract);
    setDeleteContractError(null);
  }

  function openDeleteDocumentDialog(document: Document) {
    setDeletingDocument(document);
    setDeleteDocumentError(null);
  }

  function submitCreateContract(event: FormEvent) {
    event.preventDefault();
    const trimmed = newContractTitle.trim();
    if (trimmed.length < 2) {
      setCreateContractError("O título deve ter pelo menos 2 caracteres.");
      return;
    }
    setCreateContractError(null);
    createContract.mutate(trimmed);
  }

  function submitEditContract(event: FormEvent) {
    event.preventDefault();
    if (!editingContract) return;
    const trimmed = editContractTitle.trim();
    if (trimmed.length < 2) {
      setEditContractError("O título deve ter pelo menos 2 caracteres.");
      return;
    }
    setEditContractError(null);
    updateContract.mutate({ id: editingContract.id, title: trimmed });
  }

  async function logout() {
    api.logout();
    queryClient.clear();
    setOrganizationId(null);
    setContractId(null);
    setDocumentBlob(null);
    setOrganizationName("");
    setOrganizationSlug("");
    setError(null);
    router.replace("/login");
  }
  const organizations = organizationsQuery.data ?? [];
  const contracts: Contract[] = contractsQuery.data ?? [];
  const documents: Document[] = documentsQuery.data ?? [];
  const findings = reportQuery.data?.findings ?? [];
  const selectedContract = contracts.find(
    (contract) => contract.id === contractId,
  );

  return (
    <main className="min-h-screen bg-[#f5f6f3] text-[#1c241f]">
      <aside className="fixed left-0 top-0 hidden h-screen w-60 flex-col border-r border-[#dde1da] bg-white md:flex">
        <div className="flex h-16 items-center gap-3 border-b border-[#e7e9e4] px-5">
          <span className="grid size-8 place-items-center rounded-md bg-[#17231d] text-[#d6f36a]">
            <ShieldCheck size={17} />
          </span>
          <span className="font-semibold">Jurisoft</span>
        </div>
        <div className="p-3">
          <p className="mb-2 px-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-muted-foreground">
            Organização
          </p>
          <select
            value={organizationId ?? ""}
            onChange={(event) => {
              setOrganizationId(event.target.value);
              setContractId(null);
              setDocumentBlob(null);
            }}
            className="h-10 w-full rounded-md border border-border bg-background px-2 text-sm"
          >
            <option value="" disabled>
              Selecione
            </option>
            {organizations.map((organization) => (
              <option key={organization.id} value={organization.id}>
                {organization.name}
              </option>
            ))}
          </select>
        </div>
        <nav className="flex-1 overflow-y-auto p-3">
          <p className="mb-2 px-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-muted-foreground">
            Contratos
          </p>
          {contracts.map((contract) => (
            <div
              key={contract.id}
              className={`group mb-1 flex h-11 items-center gap-1 rounded-md pr-1 ${contract.id === contractId ? "bg-[#edf2e7] font-semibold" : "hover:bg-[#f5f6f3]"}`}
            >
              <button
                type="button"
                onClick={() => {
                  setContractId(contract.id);
                  setDocumentBlob(null);
                }}
                className="flex h-full min-w-0 flex-1 items-center gap-2 px-3 text-left text-sm"
              >
                <FileText size={15} className="shrink-0" />
                <span className="truncate">{contract.title}</span>
              </button>
              <div className="flex shrink-0 items-center gap-0.5 opacity-80 transition-opacity md:opacity-0 md:group-hover:opacity-100 md:group-focus-within:opacity-100">
                <button
                  type="button"
                  onClick={() => openEditContractDialog(contract)}
                  aria-label={`Editar ${contract.title}`}
                  title="Editar contrato"
                  className="grid size-7 place-items-center rounded text-muted-foreground hover:bg-white/80 hover:text-foreground"
                >
                  <Pencil size={13} />
                </button>
                <button
                  type="button"
                  onClick={() => openDeleteContractDialog(contract)}
                  aria-label={`Remover ${contract.title}`}
                  title="Remover contrato"
                  className="grid size-7 place-items-center rounded text-muted-foreground hover:bg-red-50 hover:text-red-700"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))}
          {organizationId && (
            <button
              type="button"
              onClick={openCreateContractDialog}
              className="mt-2 flex h-9 w-full items-center gap-2 rounded-md px-3 text-sm text-muted-foreground hover:bg-[#f5f6f3] hover:text-foreground"
            >
              <Plus size={15} />
              Novo contrato
            </button>
          )}
        </nav>
        <button
          type="button"
          onClick={logout}
          className="m-3 flex h-10 items-center gap-2 rounded-md px-3 text-sm text-muted-foreground hover:bg-[#f5f6f3]"
        >
          <LogOut size={15} />
          Sair
        </button>
      </aside>

      <section className="md:ml-60">
        <header className="flex h-16 items-center justify-between gap-3 border-b border-[#dde1da] bg-white px-5 lg:px-8">
          <div className="min-w-0">
            <p className="text-xs text-muted-foreground">Contrato</p>
            <h1 className="truncate text-sm font-semibold">
              {selectedContract?.title ?? "Selecione um contrato"}
            </h1>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {organizationId && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={openCreateContractDialog}
                className="md:hidden"
              >
                <Plus size={14} />
                Novo
              </Button>
            )}
            {selectedContract && (
              <>
                <span className="rounded-md border border-[#dde1da] px-2.5 py-1.5 text-xs font-medium text-muted-foreground">
                  {selectedContract.status}
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="icon-sm"
                  onClick={() => openEditContractDialog(selectedContract)}
                  aria-label="Editar contrato"
                  title="Editar contrato"
                >
                  <Pencil size={14} />
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="icon-sm"
                  onClick={() => openDeleteContractDialog(selectedContract)}
                  aria-label="Remover contrato"
                  title="Remover contrato"
                  className="hover:border-red-200 hover:bg-red-50 hover:text-red-700"
                >
                  <Trash2 size={14} />
                </Button>
              </>
            )}
          </div>
        </header>
        {error && (
          <div className="mx-5 mt-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700 lg:mx-8">
            {error}
          </div>
        )}

        {!organizations.length && (
          <div className="m-5 max-w-md rounded-lg border border-border bg-white p-5 lg:m-8">
            <Building2 size={20} />
            <h2 className="mt-4 font-semibold">Criar organização</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Organizações isolam contratos, documentos e análises.
            </p>
            <div className="mt-5 grid gap-3">
              <input
                value={organizationName}
                onChange={(event) => setOrganizationName(event.target.value)}
                placeholder="Nome da organização"
                className="h-10 rounded-md border border-border px-3 text-sm"
              />
              <input
                value={organizationSlug}
                onChange={(event) =>
                  setOrganizationSlug(event.target.value.toLowerCase())
                }
                placeholder="slug-da-organizacao"
                className="h-10 rounded-md border border-border px-3 text-sm"
              />
              <button
                type="button"
                disabled={!organizationName || !organizationSlug}
                onClick={() => createOrganization.mutate()}
                className="h-10 rounded-md bg-[#17231d] text-sm font-semibold text-white disabled:opacity-40"
              >
                Criar organização
              </button>
            </div>
          </div>
        )}

        {organizationId && !selectedContract && organizations.length > 0 && (
          <div className="m-5 rounded-lg border border-dashed border-border bg-white p-10 text-center lg:m-8">
            <FileText className="mx-auto text-muted-foreground" />
            <h2 className="mt-3 font-semibold">Nenhum contrato selecionado</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Crie um contrato antes de enviar o PDF.
            </p>
            <Button
              type="button"
              onClick={openCreateContractDialog}
              className="mt-5 bg-[#17231d] text-white hover:bg-[#26382f]"
            >
              <Plus size={15} />
              Novo contrato
            </Button>
          </div>
        )}

        {selectedContract && (
          <div className="grid gap-4 p-5 lg:p-8 xl:grid-cols-[minmax(0,1.45fr)_380px]">
            <div>
              {documentBlob ? (
                <PdfViewer blob={documentBlob} />
              ) : (
                <label className="grid min-h-140 cursor-pointer place-items-center rounded-lg border border-dashed border-[#bcc5b8] bg-white">
                  <input
                    type="file"
                    accept="application/pdf,.pdf"
                    className="hidden"
                    onChange={(event) => {
                      const file = event.target.files?.[0];
                      if (file) uploadDocument.mutate(file);
                      event.target.value = "";
                    }}
                  />
                  <div className="text-center">
                    <span className="mx-auto grid size-11 place-items-center rounded-md bg-[#edf2e7]">
                      <UploadCloud size={20} />
                    </span>
                    <p className="mt-4 font-semibold">Enviar contrato em PDF</p>
                    <p className="mt-1 text-sm text-muted-foreground">
                      Máximo configurado pelo servidor
                    </p>
                  </div>
                </label>
              )}
            </div>
            <aside className="space-y-4">
              <section className="rounded-lg border border-border bg-white p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Processamento
                </p>
                {documents.length ? (
                  <div className="mt-4">
                    {documents.map((document) => (
                      <div
                        key={document.id}
                        className="flex items-center justify-between gap-3 border-b border-border py-3 last:border-0"
                      >
                        <div className="min-w-0">
                          <p className="truncate text-sm font-medium">
                            {document.original_filename}
                          </p>
                          <p className="mt-1 text-xs text-muted-foreground">
                            {document.page_count ?? "?"} páginas ·{" "}
                            {document.status}
                          </p>
                        </div>
                        <div className="flex shrink-0 items-center gap-1.5">
                          {document.status === "uploaded" && (
                            <button
                              type="button"
                              disabled={extractDocument.isPending}
                              onClick={() =>
                                extractDocument.mutate(document.id)
                              }
                              className="shrink-0 rounded-md border border-border px-2 py-1 text-xs font-medium hover:bg-muted disabled:opacity-50"
                            >
                              Extrair
                            </button>
                          )}
                          {document.status === "extracted" && (
                            <FileCheck2
                              size={16}
                              className="shrink-0 text-green-700"
                            />
                          )}
                          <button
                            type="button"
                            onClick={() => openDeleteDocumentDialog(document)}
                            aria-label={`Remover ${document.original_filename}`}
                            title="Remover PDF"
                            className="grid size-7 place-items-center rounded-md border border-border text-muted-foreground hover:border-red-200 hover:bg-red-50 hover:text-red-700"
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </div>
                    ))}
                    <button
                      type="button"
                      disabled={
                        !documents.some(
                          (document) => document.status === "extracted",
                        ) || createAnalysis.isPending
                      }
                      onClick={() => createAnalysis.mutate()}
                      className="mt-4 h-10 w-full rounded-md bg-[#17231d] text-sm font-semibold text-white disabled:opacity-40"
                    >
                      {createAnalysis.isPending
                        ? "Enfileirando..."
                        : "Iniciar análise"}
                    </button>
                  </div>
                ) : (
                  <p className="mt-3 text-sm text-muted-foreground">
                    Envie um PDF para iniciar.
                  </p>
                )}
              </section>
              <section className="rounded-lg border border-border bg-white p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Análise
                </p>
                {!analysisId ? (
                  <p className="mt-3 text-sm text-muted-foreground">
                    Nenhuma análise iniciada.
                  </p>
                ) : (
                  <div className="mt-4">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium">Status</span>
                      <span className="rounded-md bg-[#edf2e7] px-2 py-1 text-xs font-semibold">
                        {analysisQuery.data?.status ?? "queued"}
                      </span>
                    </div>
                    <p className="mt-3 text-xs leading-5 text-muted-foreground">
                      {analysisQuery.data?.disclaimer ??
                        "Processamento em andamento."}
                    </p>
                    {jobsQuery.data?.[0] && (
                      <div className="mt-3 border-t border-border pt-3 text-xs text-muted-foreground">
                        Job: {jobsQuery.data[0].status} · tentativa{" "}
                        {jobsQuery.data[0].attempts}/
                        {jobsQuery.data[0].max_attempts}
                        {jobsQuery.data[0].last_error && (
                          <p className="mt-2 text-red-700">
                            Erro interno registrado.
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </section>
              {findings.length > 0 && (
                <section className="rounded-lg border border-border bg-white p-4">
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                      Apontamentos
                    </p>
                    <span className="text-xs text-muted-foreground">
                      {findings.length}
                    </span>
                  </div>
                  <div className="mt-3 space-y-3">
                    {findings.map((finding) => (
                      <article
                        key={finding.id}
                        className="border-t border-border pt-3 first:border-0 first:pt-0"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold">
                            Página {finding.page_number}
                          </span>
                          <span className="rounded-md bg-[#edf2e7] px-2 py-1 text-[11px] font-semibold uppercase">
                            {finding.risk_level}
                          </span>
                        </div>
                        <p className="mt-2 text-sm font-medium">
                          {finding.category}
                        </p>
                        <p className="mt-1 text-xs leading-5 text-muted-foreground">
                          {finding.description}
                        </p>
                        {finding.clause_text && (
                          <blockquote className="mt-2 border-l-2 border-[#b9c5b1] pl-3 text-xs leading-5 text-[#4f5c53]">
                            “{finding.clause_text}”
                          </blockquote>
                        )}
                        <p className="mt-2 text-xs leading-5">
                          <span className="font-semibold">Revisão: </span>
                          {finding.suggestion}
                        </p>
                        {finding.legal_references.length > 0 && (
                          <div className="mt-2 space-y-1">
                            {finding.legal_references.map((reference) => (
                              <a
                                key={`${reference.norm_identifier}-${reference.canonical_url}`}
                                href={reference.canonical_url}
                                target="_blank"
                                rel="noreferrer"
                                className="block text-xs text-[#2f5f46] underline underline-offset-2"
                              >
                                {reference.norm_identifier} · {reference.title}
                              </a>
                            ))}
                          </div>
                        )}
                      </article>
                    ))}
                  </div>
                </section>
              )}
              <section className="rounded-md border border-[#e1d8bd] bg-[#fffaf0] p-4 text-xs leading-5 text-[#745f31]">
                Esta interface apresenta uma análise assistiva. Os apontamentos
                exigem revisão profissional e não substituem avaliação jurídica.
              </section>
            </aside>
          </div>
        )}
      </section>

      <Dialog
        open={createContractOpen}
        onOpenChange={(open) => {
          setCreateContractOpen(open);
          if (!open) {
            setNewContractTitle("");
            setCreateContractError(null);
          }
        }}
      >
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Novo contrato</DialogTitle>
            <DialogDescription>
              Informe um título para identificar este contrato no workspace.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={submitCreateContract} className="grid gap-4">
            <label className="grid gap-2 text-sm font-medium">
              Título do contrato
              <input
                type="text"
                required
                minLength={2}
                maxLength={300}
                autoFocus
                value={newContractTitle}
                onChange={(event) => setNewContractTitle(event.target.value)}
                placeholder="Ex.: Contrato de Prestação de Serviços"
                className="h-10 w-full rounded-md border border-border bg-background px-3 text-sm font-normal outline-none focus:ring-2 focus:ring-ring"
              />
            </label>
            {createContractError && (
              <p className="text-xs text-red-700">{createContractError}</p>
            )}
            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => setCreateContractOpen(false)}
              >
                Cancelar
              </Button>
              <Button
                type="submit"
                disabled={
                  newContractTitle.trim().length < 2 || createContract.isPending
                }
                className="bg-[#17231d] text-white hover:bg-[#26382f]"
              >
                {createContract.isPending ? "Criando..." : "Criar contrato"}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog
        open={Boolean(editingContract)}
        onOpenChange={(open) => {
          if (!open) {
            setEditingContract(null);
            setEditContractTitle("");
            setEditContractError(null);
          }
        }}
      >
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Editar contrato</DialogTitle>
            <DialogDescription>
              Atualize o título do contrato selecionado.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={submitEditContract} className="grid gap-4">
            <label className="grid gap-2 text-sm font-medium">
              Título do contrato
              <input
                type="text"
                required
                minLength={2}
                maxLength={300}
                autoFocus
                value={editContractTitle}
                onChange={(event) => setEditContractTitle(event.target.value)}
                placeholder="Título do contrato"
                className="h-10 w-full rounded-md border border-border bg-background px-3 text-sm font-normal outline-none focus:ring-2 focus:ring-ring"
              />
            </label>
            {editContractError && (
              <p className="text-xs text-red-700">{editContractError}</p>
            )}
            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => setEditingContract(null)}
              >
                Cancelar
              </Button>
              <Button
                type="submit"
                disabled={
                  editContractTitle.trim().length < 2 ||
                  updateContract.isPending
                }
                className="bg-[#17231d] text-white hover:bg-[#26382f]"
              >
                {updateContract.isPending ? "Salvando..." : "Salvar"}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog
        open={Boolean(deletingContract)}
        onOpenChange={(open) => {
          if (!open) {
            setDeletingContract(null);
            setDeleteContractError(null);
          }
        }}
      >
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Remover contrato</DialogTitle>
            <DialogDescription>
              Tem certeza que deseja remover o contrato{" "}
              <span className="font-medium text-foreground">
                “{deletingContract?.title}”
              </span>
              ? Ele deixará de aparecer na sua lista de contratos.
            </DialogDescription>
          </DialogHeader>
          {deleteContractError && (
            <p className="text-xs text-red-700">{deleteContractError}</p>
          )}
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setDeletingContract(null)}
            >
              Cancelar
            </Button>
            <Button
              type="button"
              variant="destructive"
              disabled={deleteContract.isPending}
              onClick={() => {
                if (deletingContract) deleteContract.mutate(deletingContract.id);
              }}
            >
              {deleteContract.isPending ? "Removendo..." : "Remover contrato"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog
        open={Boolean(deletingDocument)}
        onOpenChange={(open) => {
          if (!open) {
            setDeletingDocument(null);
            setDeleteDocumentError(null);
          }
        }}
      >
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Remover PDF</DialogTitle>
            <DialogDescription>
              Tem certeza que deseja remover o arquivo{" "}
              <span className="font-medium text-foreground">
                “{deletingDocument?.original_filename}”
              </span>{" "}
              do processamento deste contrato?
            </DialogDescription>
          </DialogHeader>
          {deleteDocumentError && (
            <p className="text-xs text-red-700">{deleteDocumentError}</p>
          )}
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setDeletingDocument(null)}
            >
              Cancelar
            </Button>
            <Button
              type="button"
              variant="destructive"
              disabled={deleteDocument.isPending}
              onClick={() => {
                if (deletingDocument) deleteDocument.mutate(deletingDocument.id);
              }}
            >
              {deleteDocument.isPending ? "Removendo..." : "Remover PDF"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </main>
  );
}
