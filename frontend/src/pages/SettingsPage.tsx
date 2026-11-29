import { useAuth } from "../auth/AuthContext";

export function SettingsPage() {
  const { user, logout } = useAuth();

  return (
    <div className="max-w-lg space-y-6">
      <h1 className="text-2xl font-semibold">Account</h1>
      <dl className="space-y-3 rounded-md border border-ink-700 bg-ink-800 p-5 text-sm">
        <div>
          <dt className="font-mono text-[11px] uppercase text-mist-500">Email</dt>
          <dd className="mt-1">{user?.email}</dd>
        </div>
        <div>
          <dt className="font-mono text-[11px] uppercase text-mist-500">User ID</dt>
          <dd className="mt-1 font-mono text-xs text-mist-300">{user?.id}</dd>
        </div>
        <div>
          <dt className="font-mono text-[11px] uppercase text-mist-500">Created</dt>
          <dd className="mt-1 text-mist-300">
            {user?.created_at ? new Date(user.created_at).toLocaleString() : "—"}
          </dd>
        </div>
      </dl>
      <p className="text-sm text-mist-400">
        Access tokens are stored in this browser only. Passwords are never written to local storage.
      </p>
      <button
        type="button"
        onClick={() => void logout()}
        className="rounded-sm border border-ink-600 px-4 py-2 text-sm"
      >
        Log out
      </button>
    </div>
  );
}