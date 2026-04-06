import { useState, useEffect, useMemo } from "react";
import { ProcessoDados, WizardMode } from "./types";
import {
  sectionValidators,
  computeIsValid,
  computeIsValidPermissive,
} from "./helpers";
import { WizardStepper, StepDefinition } from "./WizardStepper";
import { WizardFooter } from "./WizardFooter";
import { SectionProcesso } from "./sections/SectionProcesso";
import { SectionIdentificacao } from "./sections/SectionIdentificacao";
import { SectionObjetivo } from "./sections/SectionObjetivo";
import { SectionPassoAPasso } from "./sections/SectionPassoAPasso";
import { SectionResponsaveis } from "./sections/SectionResponsaveis";
import { SectionExcecoes } from "./sections/SectionExcecoes";
import { SectionMelhorias } from "./sections/SectionMelhorias";
import { SectionRevisao } from "./sections/SectionRevisao";

const STEPS: StepDefinition[] = [
  { key: "processo", label: "Processo" },
  { key: "identificacao", label: "Identificação" },
  { key: "objetivo", label: "Objetivo" },
  { key: "passoapasso", label: "Passo a Passo" },
  { key: "responsaveis", label: "Responsáveis" },
  { key: "excecoes", label: "Exceções" },
  { key: "melhorias", label: "Melhorias" },
  { key: "revisao", label: "Revisão" },
];

export interface FormWizardProps {
  dados: ProcessoDados;
  onChange: (updater: (prev: ProcessoDados) => ProcessoDados) => void;
  mode: WizardMode;
  /** Disparado quando o usuario clica em Enviar (so no modo public, na ultima secao) */
  onSubmit?: () => void;
  /** Indica que o submit esta em andamento */
  isSubmitting?: boolean;
  /** Nome do processo (vem do backend, exibido em algumas secoes) */
  nomeProcesso?: string | null;
  /** Callback para upload de imagens (opcional) */
  uploadImage?: (stepNumber: number, file: File) => Promise<string>;
  /** Chave para persistir currentStep entre reloads (geralmente o token) */
  persistKey?: string;
  /** Footer fixo no rodape do viewport (default true). Use false dentro de dialog. */
  stickyFooter?: boolean;
}

export function FormWizard({
  dados,
  onChange,
  mode,
  onSubmit,
  isSubmitting = false,
  nomeProcesso,
  uploadImage,
  persistKey,
  stickyFooter = true,
}: FormWizardProps) {
  const [currentStep, setCurrentStep] = useState(0);
  const [visited, setVisited] = useState<Set<number>>(new Set([0]));
  const [sectionErrors, setSectionErrors] = useState<Record<string, string>>({});
  const [showError, setShowError] = useState<string | undefined>();

  // Restaurar currentStep do sessionStorage
  useEffect(() => {
    if (!persistKey) return;
    try {
      const savedStep = sessionStorage.getItem(`wizard-step-${persistKey}`);
      const savedVisited = sessionStorage.getItem(`wizard-visited-${persistKey}`);
      if (savedStep !== null) {
        const n = parseInt(savedStep, 10);
        if (!isNaN(n) && n >= 0 && n < STEPS.length) {
          setCurrentStep(n);
        }
      }
      if (savedVisited) {
        const arr = JSON.parse(savedVisited) as number[];
        setVisited(new Set(arr));
      }
    } catch {
      // ignore
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [persistKey]);

  // Persistir currentStep
  useEffect(() => {
    if (!persistKey) return;
    try {
      sessionStorage.setItem(`wizard-step-${persistKey}`, String(currentStep));
      sessionStorage.setItem(
        `wizard-visited-${persistKey}`,
        JSON.stringify(Array.from(visited))
      );
    } catch {
      // ignore
    }
  }, [currentStep, visited, persistKey]);

  const isAdmin = mode === "admin";
  const isLastStep = currentStep === STEPS.length - 1;

  const handleBack = () => {
    setShowError(undefined);
    setSectionErrors({});
    setCurrentStep((s) => Math.max(0, s - 1));
  };

  const handleNext = () => {
    // Em admin, nao bloqueia avancar
    if (!isAdmin) {
      const result = sectionValidators[currentStep](dados);
      if (!result.ok) {
        setSectionErrors(result.errors);
        setShowError("Preencha os campos obrigatorios desta secao");
        return;
      }
    }
    setSectionErrors({});
    setShowError(undefined);
    setCurrentStep((s) => {
      const next = Math.min(STEPS.length - 1, s + 1);
      setVisited((v) => new Set(v).add(next));
      return next;
    });
  };

  const handleStepClick = (i: number) => {
    setShowError(undefined);
    setSectionErrors({});
    setCurrentStep(i);
    setVisited((v) => new Set(v).add(i));
  };

  const handleSubmit = () => {
    if (!onSubmit) return;
    if (!computeIsValid(dados)) {
      setShowError("Existem campos obrigatorios nao preenchidos");
      return;
    }
    onSubmit();
  };

  const canSubmit = useMemo(() => computeIsValid(dados), [dados]);

  // No admin, validacao e permissiva e o footer nao mostra Enviar
  const disableNextButton = !isAdmin && false; // Avancar nunca disable; valida no click

  return (
    <div className="flex flex-col min-h-full">
      <WizardStepper
        steps={STEPS}
        currentStep={currentStep}
        visited={visited}
        onStepClick={handleStepClick}
        freeNavigation={isAdmin}
      />

      <div className="flex-1 max-w-3xl mx-auto w-full px-4 py-6">
        {currentStep === 0 && (
          <SectionProcesso
            dados={dados}
            onChange={onChange}
            nomeProcesso={nomeProcesso}
            errors={sectionErrors}
          />
        )}
        {currentStep === 1 && (
          <SectionIdentificacao
            dados={dados}
            onChange={onChange}
            errors={sectionErrors}
          />
        )}
        {currentStep === 2 && (
          <SectionObjetivo
            dados={dados}
            onChange={onChange}
            errors={sectionErrors}
          />
        )}
        {currentStep === 3 && (
          <SectionPassoAPasso
            dados={dados}
            onChange={onChange}
            uploadImage={uploadImage}
            errors={sectionErrors}
          />
        )}
        {currentStep === 4 && (
          <SectionResponsaveis
            dados={dados}
            onChange={onChange}
            errors={sectionErrors}
          />
        )}
        {currentStep === 5 && (
          <SectionExcecoes
            dados={dados}
            onChange={onChange}
            errors={sectionErrors}
          />
        )}
        {currentStep === 6 && (
          <SectionMelhorias
            dados={dados}
            onChange={onChange}
            errors={sectionErrors}
          />
        )}
        {currentStep === 7 && (
          <SectionRevisao dados={dados} nomeProcesso={nomeProcesso} />
        )}
      </div>

      <WizardFooter
        currentStep={currentStep}
        totalSteps={STEPS.length}
        onBack={handleBack}
        onNext={handleNext}
        onSubmit={handleSubmit}
        disableNext={disableNextButton}
        canSubmit={canSubmit}
        isSubmitting={isSubmitting}
        hideSubmit={isAdmin}
        error={showError}
        sticky={stickyFooter}
      />
    </div>
  );
}

/** Limpa o estado persistido do wizard ao final do submit */
export function clearWizardState(persistKey: string) {
  try {
    sessionStorage.removeItem(`wizard-step-${persistKey}`);
    sessionStorage.removeItem(`wizard-visited-${persistKey}`);
  } catch {
    // ignore
  }
}
