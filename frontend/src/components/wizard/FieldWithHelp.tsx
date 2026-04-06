import { ReactNode } from "react";
import { HelpCircle } from "lucide-react";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { FIELD_META } from "./fieldMetadata";

export interface FieldWithHelpProps {
  /** Chave em FIELD_META; usada para puxar label/helper/ajuda */
  fieldKey: string;
  value: string;
  onChange: (value: string) => void;
  /** Renderiza Textarea em vez de Input */
  multiline?: boolean;
  /** Numero de linhas do textarea (default 3) */
  rows?: number;
  /** Placeholder explicito (sobrepoe o helper como placeholder) */
  placeholder?: string;
  /** Mensagem de erro inline */
  error?: string;
  /** Marca o campo como obrigatorio (adiciona asterisco no label) */
  required?: boolean;
  /** Conteudo extra renderizado entre o input e o helper text */
  children?: ReactNode;
  disabled?: boolean;
}

export function FieldWithHelp({
  fieldKey,
  value,
  onChange,
  multiline = false,
  rows = 3,
  placeholder,
  error,
  required = false,
  children,
  disabled = false,
}: FieldWithHelpProps) {
  const meta = FIELD_META[fieldKey];
  if (!meta) {
    // Fail-soft: mostra um aviso visual em dev mas nao quebra
    return (
      <div className="text-xs text-destructive">
        FIELD_META.{fieldKey} nao encontrado
      </div>
    );
  }

  const inputId = `field-${fieldKey}`;
  const ph = placeholder ?? meta.helper;

  return (
    <div className="space-y-1.5">
      <div className="flex items-center gap-1.5">
        <Label htmlFor={inputId} className="text-sm">
          {meta.label}
          {required && <span className="text-destructive ml-0.5">*</span>}
        </Label>
        <Popover>
          <PopoverTrigger asChild>
            <button
              type="button"
              className="text-muted-foreground hover:text-foreground transition-colors"
              aria-label="Ajuda"
            >
              <HelpCircle className="h-3.5 w-3.5" />
            </button>
          </PopoverTrigger>
          <PopoverContent
            side="top"
            align="start"
            className="text-xs leading-relaxed max-w-sm"
          >
            <p className="font-semibold mb-1">{meta.label}</p>
            <p className="text-muted-foreground">{meta.ajuda}</p>
          </PopoverContent>
        </Popover>
      </div>

      {multiline ? (
        <Textarea
          id={inputId}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={ph}
          rows={rows}
          disabled={disabled}
          className={error ? "border-destructive" : ""}
        />
      ) : (
        <Input
          id={inputId}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={ph}
          disabled={disabled}
          className={error ? "border-destructive" : ""}
        />
      )}

      {children}

      {error ? (
        <p className="text-xs text-destructive">{error}</p>
      ) : (
        <p className="text-xs text-muted-foreground italic">
          Tem duvida sobre esta pergunta? Clique em <HelpCircle className="h-3 w-3 inline" />
        </p>
      )}
    </div>
  );
}
