"use client";

import { useRouter } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";

function messageForAuthError(mode: "login" | "register", caught: unknown) {
  const raw = caught instanceof Error ? caught.message : "";
  if (
    mode === "login" &&
    (raw === "LOGIN_BAD_CREDENTIALS" || raw === "Erro 400" || raw === "Erro 401")
  ) {
    return "E-mail ou senha incorretos.";
  }
  return raw || "Não foi possível autenticar.";
}

export function AuthScreen({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "register") await api.register(email, password);
      await api.login(email, password);
      router.replace("/");
    } catch (caught) {
      setError(messageForAuthError(mode, caught));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="grid min-h-screen lg:grid-cols-[1.05fr_0.95fr]">
      <section className="hidden bg-[#17231d] text-white lg:flex lg:flex-col lg:justify-between lg:p-12">
        <div className="flex items-center gap-3 text-sm font-semibold">
          <span className="grid size-9 place-items-center rounded-md bg-[#d6f36a] text-[#17231d]">
            <ShieldCheck size={19} />
          </span>
          Jurisoft
        </div>
        <div className="max-w-xl">
          <p className="mb-5 text-xs font-semibold uppercase tracking-[0.18em] text-[#d6f36a]">
            Análise assistiva
          </p>
          <h1 className="text-5xl font-semibold leading-[1.05]">
            Contratos revisados com contexto jurídico.
          </h1>
          <p className="mt-6 max-w-lg text-sm leading-7 text-white/70">
            Identifique riscos, vincule apontamentos às páginas e mantenha
            referências verificáveis por análise.
          </p>
        </div>
        <p className="text-xs text-white/45">
          Ferramenta de apoio. Não substitui avaliação profissional.
        </p>
      </section>

      <section className="flex items-center justify-center px-6 py-12">
        <form onSubmit={submit} className="w-full max-w-sm">
          <div className="mb-9">
            <p className="text-sm text-muted-foreground">Workspace jurídico</p>
            <h1 className="mt-1 text-3xl font-semibold">
              {mode === "login" ? "Acessar conta" : "Criar conta"}
            </h1>
          </div>
          {error && (
            <div className="mb-5 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}
          <label className="block text-sm font-medium">
            E-mail
            <input
              type="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="mt-2 h-11 w-full rounded-md border border-border bg-background px-3 outline-none focus:ring-2 focus:ring-ring"
              placeholder="nome@empresa.com"
            />
          </label>
          <label className="mt-4 block text-sm font-medium">
            Senha
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="mt-2 h-11 w-full rounded-md border border-border bg-background px-3 outline-none focus:ring-2 focus:ring-ring"
            />
          </label>
          <button
            type="submit"
            disabled={submitting}
            className="mt-6 h-11 w-full rounded-md bg-[#17231d] text-sm font-semibold text-white hover:bg-[#26382f] disabled:opacity-40"
          >
            {submitting
              ? "Aguarde..."
              : mode === "login"
                ? "Entrar"
                : "Criar conta"}
          </button>
          <a
            href={mode === "login" ? "/register" : "/login"}
            className="mt-4 block w-full text-center text-sm text-muted-foreground hover:text-foreground"
          >
            {mode === "login" ? "Criar uma conta" : "Já tenho uma conta"}
          </a>
        </form>
      </section>
    </main>
  );
}
