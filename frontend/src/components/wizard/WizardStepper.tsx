import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

export interface StepDefinition {
  key: string;
  label: string;
}

export interface WizardStepperProps {
  steps: StepDefinition[];
  currentStep: number;
  visited: Set<number>;
  onStepClick: (index: number) => void;
  /** Mantido por retrocompat — todos os passos sao sempre clicaveis hoje */
  freeNavigation?: boolean;
}

export function WizardStepper({
  steps,
  currentStep,
  visited,
  onStepClick,
}: WizardStepperProps) {
  // Navegacao SEMPRE livre: o usuario pode clicar em qualquer botao do stepper
  // a qualquer momento. A validacao acontece apenas ao tentar enviar o
  // formulario (botao "Enviar Procedimento" na ultima secao).
  return (
    <>
      {/* Mobile: texto compacto */}
      <div className="sm:hidden text-center py-3 px-4 border-b bg-muted/30">
        <p className="text-xs text-muted-foreground">
          Seção {currentStep + 1} de {steps.length}
        </p>
        <p className="text-sm font-display font-semibold text-foreground">
          {steps[currentStep]?.label}
        </p>
      </div>

      {/* Desktop: stepper horizontal */}
      <div className="hidden sm:flex items-start justify-between gap-1 py-4 px-2 overflow-x-auto">
        {steps.map((step, i) => {
          // Visitado = ou foi expressamente passado pelo usuario, ou esta antes do current
          const done = (visited.has(i) || i < currentStep) && i !== currentStep;
          const active = i === currentStep;

          return (
            <div
              key={step.key}
              className="flex items-start gap-1 flex-1 min-w-[60px]"
            >
              <button
                type="button"
                onClick={() => onStepClick(i)}
                className="flex flex-col items-center gap-1.5 flex-1 cursor-pointer group"
              >
                <div
                  className={cn(
                    "h-8 w-8 rounded-full border-2 flex items-center justify-center text-xs font-bold transition-all shrink-0 group-hover:scale-110",
                    done && "bg-primary border-primary text-primary-foreground",
                    active &&
                      "border-primary text-primary bg-primary/5 ring-2 ring-primary/20",
                    !done &&
                      !active &&
                      "border-muted-foreground/30 text-muted-foreground group-hover:border-primary/50 group-hover:text-primary"
                  )}
                >
                  {done ? <Check className="h-4 w-4" /> : i + 1}
                </div>
                <span
                  className={cn(
                    "text-[10px] leading-tight text-center max-w-[80px] transition-colors",
                    active && "text-foreground font-medium",
                    !active &&
                      "text-muted-foreground group-hover:text-foreground"
                  )}
                >
                  {step.label}
                </span>
              </button>
              {i < steps.length - 1 && (
                <div
                  className={cn(
                    "flex-1 h-0.5 mt-4 transition-colors",
                    done ? "bg-primary" : "bg-muted"
                  )}
                />
              )}
            </div>
          );
        })}
      </div>
    </>
  );
}
