import { Plus, Sparkles } from "lucide-react";
import { Badge, Button, PageHeader } from "@/components/ui";

interface CompaniesHeaderProps {
  onAddCompany: () => void;
  isDemo?: boolean;
}

export default function CompaniesHeader({
  onAddCompany,
  isDemo = false,
}: CompaniesHeaderProps) {
  return (
    <PageHeader
      eyebrow="Administration"
      title="Companies"
      subtitle="Manage all registered companies in the system"
      action={
        <div className="flex items-center gap-3">
          {isDemo ? (
            <Badge variant="warning">
              <Sparkles className="h-3 w-3" /> Demo data
            </Badge>
          ) : null}
          <Button onClick={onAddCompany}>
            <Plus className="h-4 w-4" />
            Add Company
          </Button>
        </div>
      }
    />
  );
}
