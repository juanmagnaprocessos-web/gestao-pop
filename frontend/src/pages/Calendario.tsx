import { useState, useMemo } from "react";
import { CalendarDays, AlertTriangle, CheckCircle2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Calendar } from "@/components/ui/calendar";
import { useQuery } from "@tanstack/react-query";
import { fetchCalendarReviews, fetchUpcomingReviews } from "@/lib/api-helpers";
import { format, isSameDay, isBefore } from "date-fns";
import { ptBR } from "date-fns/locale";

export default function Calendario() {
  const [selectedDate, setSelectedDate] = useState<Date | undefined>(new Date());
  const [currentMonth, setCurrentMonth] = useState(new Date());

  const { data: calendarReviews = [] } = useQuery({
    queryKey: ["calendar-reviews", currentMonth.getMonth() + 1, currentMonth.getFullYear()],
    queryFn: () => fetchCalendarReviews(currentMonth.getMonth() + 1, currentMonth.getFullYear()),
  });

  const { data: upcomingReviews = [] } = useQuery({
    queryKey: ["upcoming-reviews"],
    queryFn: () => fetchUpcomingReviews(30),
  });

  const reviewDates = useMemo(
    () => calendarReviews.map((p: any) => new Date(p.data_revisao)),
    [calendarReviews]
  );

  const selectedDayProcesses = useMemo(
    () =>
      selectedDate
        ? calendarReviews.filter((p: any) => isSameDay(new Date(p.data_revisao), selectedDate))
        : [],
    [selectedDate, calendarReviews]
  );

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-display font-bold text-foreground">Calendário</h1>
        <p className="text-muted-foreground mt-1">
          Acompanhe as datas de revisão dos procedimentos
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[auto_1fr]">
        <Card className="border shadow-sm">
          <CardContent className="p-4">
            <Calendar
              mode="single"
              selected={selectedDate}
              onSelect={setSelectedDate}
              onMonthChange={setCurrentMonth}
              locale={ptBR}
              modifiers={{ review: reviewDates }}
              modifiersClassNames={{ review: "bg-primary/20 text-primary font-bold" }}
            />
          </CardContent>
        </Card>

        <div className="space-y-6">
          {selectedDate && (
            <Card className="border shadow-sm">
              <CardHeader>
                <CardTitle className="text-lg font-display flex items-center gap-2">
                  <CalendarDays className="h-5 w-5 text-primary" />
                  {format(selectedDate, "dd 'de' MMMM 'de' yyyy", { locale: ptBR })}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {selectedDayProcesses.length === 0 ? (
                  <p className="text-sm text-muted-foreground">Nenhuma revisão nesta data.</p>
                ) : (
                  <div className="space-y-2">
                    {selectedDayProcesses.map((p: any) => (
                      <div key={p.id} className="flex items-center gap-3 p-3 rounded-lg border">
                        <CheckCircle2 className="h-4 w-4 text-primary shrink-0" />
                        <div>
                          <p className="font-medium text-sm">{p.nome}</p>
                          <Badge variant="outline" className="text-xs mt-0.5">
                            {p.departamento_nome || p.departamento_sigla}
                          </Badge>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          <Card className="border shadow-sm">
            <CardHeader>
              <CardTitle className="text-lg font-display flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-warning" />
                Revisões Próximas (30 dias)
              </CardTitle>
            </CardHeader>
            <CardContent>
              {upcomingReviews.length === 0 ? (
                <p className="text-sm text-muted-foreground">Nenhuma revisão nos próximos 30 dias.</p>
              ) : (
                <div className="space-y-2">
                  {upcomingReviews.map((p: any) => (
                    <div key={p.id} className="flex items-center justify-between p-3 rounded-lg border">
                      <div>
                        <p className="font-medium text-sm">{p.nome}</p>
                        <Badge variant="outline" className="text-xs mt-0.5">
                          {p.departamento_nome || p.departamento_sigla}
                        </Badge>
                      </div>
                      <Badge
                        variant={isBefore(new Date(p.data_revisao), new Date()) ? "destructive" : "secondary"}
                        className="text-xs"
                      >
                        {format(new Date(p.data_revisao), "dd/MM/yyyy")}
                      </Badge>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
