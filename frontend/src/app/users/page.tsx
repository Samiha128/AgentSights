"use client";

import { useState, useEffect, useCallback } from "react";
import {
  UsersHeader,
  UsersStats,
  UsersFilters,
  UsersTable,
  UserModal,
} from "@/components/admin/users";
import { usersApi } from "@/lib/api";
import { errorMessage } from "@/lib/mappers";
import ErrorPanel from "@/components/ui/ErrorPanel";
import { useAuthStore } from "@/store/authStore";
import { useToast, ConfirmDialog } from "@/components/ui";

export default function UsersPage() {
  const { user: currentUser } = useAuthStore();
  const toast = useToast();
  const [searchQuery, setSearchQuery] = useState("");
  const [filterRole, setFilterRole] = useState<string>("all");
  const [selectedUser, setSelectedUser] = useState<any>(null);
  const [showModal, setShowModal] = useState(false);
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [savingUser, setSavingUser] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<{
    open: boolean;
    userId: number | null;
  }>({
    open: false,
    userId: null,
  });

  const fetchUsers = useCallback(async () => {
    try {
      setLoading(true);
      setLoadError(null);
      const response = await usersApi.getAllUsers(
        filterRole === "all" ? undefined : filterRole,
      );
      setUsers(response.data || []);
    } catch (error) {
      setLoadError(errorMessage(error));
    } finally {
      setLoading(false);
    }
  }, [filterRole]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  const filteredUsers = users.filter((user) => {
    if (currentUser && user.id === currentUser.id) return false;

    const matchesRole =
      filterRole === "all" || user.role === filterRole;
    if (!matchesRole) return false;

    const matchesSearch =
      user.first_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      user.last_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      user.email?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      user.username?.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesSearch;
  });

  const handleAddUser = () => {
    setSelectedUser(null);
    setShowModal(true);
  };

  const handleEditUser = (user: any) => {
    setSelectedUser(user);
    setShowModal(true);
  };

  const handleDeleteUser = async (id: number) => {
    if (currentUser && id === currentUser.id) {
      toast.warning("You cannot delete your own account!");
      return;
    }
    setConfirmDelete({ open: true, userId: id });
  };

  const executeDeleteUser = async () => {
    const id = confirmDelete.userId;
    setConfirmDelete({ open: false, userId: null });
    if (!id) return;

    try {
      await usersApi.deleteUser(id);
      toast.success("User deactivated");
      await fetchUsers();
    } catch (error) {
      console.error("Failed to delete user:", error);
      toast.error(errorMessage(error));
    }
  };

  const handleSaveUser = async (userData: any) => {
    setSavingUser(true);
    try {
      const company = userData.company ? parseInt(userData.company) : null;
      const reporting_to = userData.reporting_to
        ? parseInt(userData.reporting_to)
        : null;

      if (selectedUser) {
        // The API only accepts these fields on update (username and password cannot be changed here).
        await usersApi.updateUser(selectedUser.id, {
          email: userData.email,
          first_name: userData.first_name,
          last_name: userData.last_name,
          phone: userData.phone,
          company,
          role: userData.role,
          reporting_to: userData.role === "agent" ? reporting_to : null,
          is_active: userData.is_active,
        });
      } else {
        const payload = {
          username: userData.username,
          email: userData.email,
          password: userData.password,
          first_name: userData.first_name,
          last_name: userData.last_name,
          phone: userData.phone,
          company,
          reporting_to,
        };
        if (userData.role === "agent") {
          await usersApi.createAgent(payload);
        } else if (userData.role === "head_of_department") {
          await usersApi.createHead({ ...payload, reporting_to: null });
        } else {
          throw new Error("Admin users are created with createsuperuser, not from this page.");
        }
      }
      setShowModal(false);
      toast.success(
        selectedUser
          ? "User updated successfully"
          : "User created successfully",
      );
      await fetchUsers();
    } catch (error) {
      toast.error(errorMessage(error, "Failed to save user"));
    } finally {
      setSavingUser(false);
    }
  };

  if (loadError) {
    return <ErrorPanel message={loadError} onRetry={fetchUsers} />;
  }

  const stats = {
    total: users.length,
    admins: users.filter((u) => u.role === "admin").length,
    heads: users.filter((u) => u.role === "head_of_department").length,
    agents: users.filter((u) => u.role === "agent").length,
    active: users.filter((u) => u.is_active).length,
  };

  if (loading) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading users">
        <div className="h-9 w-56 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {[0, 1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]"
            />
          ))}
        </div>
        <div className="h-[420px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <UsersHeader onAddUser={handleAddUser} />

      <UsersStats
        total={stats.total}
        admins={stats.admins}
        heads={stats.heads}
        agents={stats.agents}
        active={stats.active}
      />

      <UsersFilters
        searchQuery={searchQuery}
        setSearchQuery={setSearchQuery}
        filterRole={filterRole}
        setFilterRole={setFilterRole}
      />

      <UsersTable
        users={filteredUsers}
        currentUserId={currentUser?.id}
        onEdit={handleEditUser}
        onDelete={handleDeleteUser}
      />

      {showModal && (
        <UserModal
          user={selectedUser}
          onClose={() => setShowModal(false)}
          onSave={handleSaveUser}
          saving={savingUser}
        />
      )}

      <ConfirmDialog
        open={confirmDelete.open}
        title="Deactivate User"
        message="The user will be deactivated and can no longer sign in. Their calls and history are kept."
        confirmLabel="Deactivate User"
        variant="danger"
        onConfirm={executeDeleteUser}
        onClose={() => setConfirmDelete({ open: false, userId: null })}
      />
    </div>
  );
}
