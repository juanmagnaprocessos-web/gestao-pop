import { Button } from "@/components/ui/button";
import { ChevronLeft, ChevronRight, CheckCircle2, Loader2 } from "lucide-react";

export interface WizardFooterProps {
  currentStep: number;
  totalSteps: number;
  onBack: () => void;
  onNext: () => void;
  /** Acionado quando estiver na ultima secao */
  onSubmit?: () => void;
  /** Desabilita o botao Avancar/Enviar (validacao falhou) */
  disableNext?: boolean;
  /** Desabilita o botao Enviar (validacao final) */
  canSubmit?: boolean;
  isSubmitting?: boolean;
  /** Em modo admin nao mostra "Enviar" e nao bloqueia avancar */
  hideSubmit?: boolean;
  /** Mensagem de erro inline (validacao da secao) */
  error?: string;
  /** Sticky no rodape do viewport (default true). Use false dentro de dialog. */
  sticky?: boolean;
}

export function WizardFooter({
  currentStep,
  totalSteps,
  onBack,
  onNext,
  onSubmit,
  disableNext = false,
  canSubmit = true,
  isSubmitting = false,
  hideSubmit = false,
  error,
  sticky = true,
}: WizardFooterProps) {
  const isLastStep = currentStep === totalSteps - 1;
  const showSubmit = isLastStep && !hideSubmit;

  return (
    <div
      className={
        sticky
          ? "sticky bottom-0 left-0 right-0 border-t bg-card/95 backdrop-blur-sm"
          : "border-t bg-card mt-4"
      }
    >
      <div className="max-w-3xl mx-auto px-4 py-3">
        {error && (
          <p className="text-xs text-destructive mb-2 text-center">{error}</p>
        )}
        <div className="flex items-center justify-between gap-3">
          <Button
            variant="ghost"
            onClick={onBack}
            disabled={currentStep === 0 || isSubmitting}
            className="gap-1"
          >
            <ChevronLeft className="h-4 w-4" />
            Voltar
          </Button>

          {showSubmit ? (
            <Button
              onClick={onSubmit}
              disabled={!canSubmit || isSubmitting}
              size="lg"
              className="gap-2"
            >
              {isSubmitting ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <CheckCircle2 className="h-4 w-4" />
              )}
              Enviar Procedimento
            </Button>
          ) : (
            <Button onClick={onNext} disabled={disableNext} className="gap-1">
              Avançar
              <ChevronRight className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
