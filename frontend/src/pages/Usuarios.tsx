import { useState } from "react";
import { Users, Building2, Plus, Trash2, Loader2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from "@/components/ui/dialog";
import { useToast } from "@/hooks/use-toast";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchDepartments, fetchUsers, createUser } from "@/lib/api-helpers";
import api from "@/api/client";

const perfilLabels: Record<string, string> = {
  admin: "Administrador",
  validador: "Validador",
  visualizador: "Visualizador",
};

const perfilVariants: Record<string, "default" | "secondary" | "outline"> = {
  admin: "default",
  validador: "secondary",
  visualizador: "outline",
};

async function createDepartment(nome: string, sigla: string) {
  const { data } = await api.post("/departamentos", { nome, sigla });
  return data;
}

async function deleteDepartment(id: number) {
  const { data } = await api.delete(`/departamentos/${id}`);
  return data;
}

export default function UsuariosPage() {
  const [deptOpen, setDeptOpen] = useState(false);
  const [userOpen, setUserOpen] = useState(false);
  const [name, setName] = useState("");
  const [abbr, setAbbr] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [perfil, setPerfil] = useState("visualizador");
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const { data: departments = [], isLoading: isLoadingDepts } = useQuery({
    queryKey: ["departments"],
    queryFn: fetchDepartments,
  });

  const { data: users = [], isLoading: isLoadingUsers } = useQuery({
    queryKey: ["users"],
    queryFn: fetchUsers,
  });

  const createDeptMut = useMutation({
    mutationFn: () => createDepartment(name, abbr.toUpperCase()),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["departments"] });
      setDeptOpen(false);
      setName("");
      setAbbr("");
      toast({ title: "Departamento criado!" });
    },
    onError: () => toast({ variant: "destructive", title: "Erro ao criar departamento" }),
  });

  const deleteDeptMut = useMutation({
    mutationFn: deleteDepartment,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["departments"] });
      toast({ title: "Departamento removido" });
    },
    onError: () =>
      toast({ variant: "destructive", title: "Erro", description: "Departamento pode estar em uso." }),
  });

  const createUserMut = useMutation({
    mutationFn: () => createUser(fullName, email, password, perfil),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      setUserOpen(false);
      setFullName("");
      setEmail("");
      setPassword("");
      setPerfil("visualizador");
      toast({ title: "Usuário criado com sucesso!" });
    },
    onError: () => toast({ variant: "destructive", title: "Erro ao criar usuário" }),
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-display font-bold text-foreground">Configurações</h1>
        <p className="text-muted-foreground mt-1">
          Gerencie departamentos e usuários do sistema
        </p>
      </div>

      {/* Departments */}
      <Card className="border shadow-sm">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-lg font-display flex items-center gap-2">
            <Building2 className="h-5 w-5 text-primary" />
            Departamentos
          </CardTitle>
          <Dialog open={deptOpen} onOpenChange={setDeptOpen}>
            <DialogTrigger asChild>
              <Button size="sm" className="gap-1.5">
                <Plus className="h-3.5 w-3.5" /> Novo
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle className="font-display">Novo Departamento</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 py-4">
                <div className="space-y-2">
                  <Label>Nome</Label>
                  <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Ex: Recursos Humanos" />
                </div>
                <div className="space-y-2">
                  <Label>Sigla</Label>
                  <Input value={abbr} onChange={(e) => setAbbr(e.target.value)} placeholder="Ex: RH" maxLength={5} />
                </div>
              </div>
              <DialogFooter>
                <Button onClick={() => createDeptMut.mutate()} disabled={!name || !abbr || createDeptMut.isPending}>
                  {createDeptMut.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : "Criar"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </CardHeader>
        <CardContent>
          {isLoadingDepts ? (
            <div className="flex justify-center py-8">
              <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
          ) : departments.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
              <Building2 className="h-10 w-10 mb-3 opacity-30" />
              <p className="text-sm">Nenhum departamento cadastrado</p>
            </div>
          ) : (
            <div className="space-y-2">
              {departments.map((d) => (
                <div key={d.id} className="flex items-center justify-between p-3 rounded-lg border">
                  <div>
                    <p className="font-medium text-foreground">{d.nome}</p>
                    <p className="text-xs text-muted-foreground font-mono">{d.sigla}</p>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => deleteDeptMut.mutate(d.id)}
                    disabled={deleteDeptMut.isPending}
                  >
                    <Trash2 className="h-4 w-4 text-destructive" />
                  </Button>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Users */}
      <Card className="border shadow-sm">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-lg font-display flex items-center gap-2">
            <Users className="h-5 w-5 text-primary" />
            Usuários do Sistema
          </CardTitle>
          <Dialog open={userOpen} onOpenChange={setUserOpen}>
            <DialogTrigger asChild>
              <Button size="sm" className="gap-1.5">
                <Plus className="h-3.5 w-3.5" /> Novo Usuário
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle className="font-display">Cadastrar Usuário</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 py-4">
                <div className="space-y-2">
                  <Label>Nome completo</Label>
                  <Input value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Ex: João da Silva" />
                </div>
                <div className="space-y-2">
                  <Label>E-mail</Label>
                  <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="usuario@empresa.com" />
                </div>
                <div className="space-y-2">
                  <Label>Senha temporária</Label>
                  <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Mínimo de 8 caracteres" />
                </div>
                <div className="space-y-2">
                  <Label>Perfil</Label>
                  <Select value={perfil} onValueChange={setPerfil}>
                    <SelectTrigger>
                      <SelectValue placeholder="Selecione o perfil" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="admin">Administrador</SelectItem>
                      <SelectItem value="validador">Validador</SelectItem>
                      <SelectItem value="visualizador">Visualizador</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <DialogFooter>
                <Button
                  onClick={() => createUserMut.mutate()}
                  disabled={!fullName || !email || password.length < 8 || createUserMut.isPending}
                >
                  {createUserMut.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : "Criar Usuário"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </CardHeader>
        <CardContent>
          {isLoadingUsers ? (
            <div className="flex justify-center py-8">
              <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
          ) : users.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
              <Users className="h-10 w-10 mb-3 opacity-30" />
              <p className="text-sm">Nenhum usuário cadastrado</p>
            </div>
          ) : (
            <div className="space-y-2">
              {users.map((u: any) => (
                <div key={u.id} className="flex items-center justify-between p-3 rounded-lg border">
                  <div>
                    <p className="font-medium text-foreground">{u.nome || "Sem nome"}</p>
                    <p className="text-xs text-muted-foreground">{u.email || "Sem e-mail"}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant={perfilVariants[u.perfil] || "outline"} className="text-xs">
                      {perfilLabels[u.perfil] || u.perfil}
                    </Badge>
                    {u.ativo === false && (
                      <Badge variant="destructive" className="text-xs">Inativo</Badge>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
