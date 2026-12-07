import { UserPlus, Sparkles } from "lucide-react";
import { Badge, Button, PageHeader } from "@/components/ui";

interface UsersHeaderProps {
  onAddUser: () => void;
  isDemo?: boolean;
}

export default function UsersHeader({
  onAddUser,
  isDemo = false,
}: UsersHeaderProps) {
  return (
    <PageHeader
      eyebrow="Administration"
      title="Users"
      subtitle="Manage all users and their roles in the system"
      action={
        <div className="flex items-center gap-3">
          {isDemo ? (
            <Badge variant="warning">
              <Sparkles className="h-3 w-3" /> Demo data
            </Badge>
          ) : null}
          <Button onClick={onAddUser}>
            <UserPlus className="h-4 w-4" />
            Add User
          </Button>
        </div>
      }
    />
  );
}
