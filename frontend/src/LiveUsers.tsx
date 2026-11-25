import { useEffect, useRef, useState, type FormEvent } from 'react';
import { isAdministrator, refreshSessionUser, useAuth, type InternalUser, type Role } from './auth';
import { useLanguage } from './i18n';
import {
  ALL_ROLES,
  createUser,
  deactivateUser,
  listRoles,
  listUsers,
  normalizeRoles,
  replaceUserRoles,
  UserManagementError,
  validatePasswordBytes,
} from './users';
import { usersCopy } from './users-copy';
import { Button, Notice, PageHeading, Panel, StatePanel, StatusBadge, TextField } from './components/ui';

type FormErrorKey = 'invalidInput' | 'invalidServer' | 'duplicateEmail' | 'userMissing' | 'rolesRequired' | 'mutationUnavailable' | 'deactivationConflict' | 'deactivationUnavailable';

export function LiveUsers() {
  const session = useAuth(state => state.session);
  const t = usersCopy[useLanguage(state => state.language)];
  if (session?.demo) return <Notice role="status">{t.demoUnavailable}</Notice>;
  const allowed = !!session && !session.demo && !!session.token && session.user.active && session.expiresAt > Date.now() && isAdministrator(session.user);
  return allowed ? <LiveUserManagement key={session.token} /> : <StatePanel kind="denied" message={t.denied} />;
}

function toggleRole(current: Role[], role: Role, checked: boolean): Role[] {
  return normalizeRoles(checked ? [...current, role] : current.filter(item => item !== role));
}

function LiveUserManagement() {
  const t = usersCopy[useLanguage(state => state.language)];
  const currentUserId = useAuth(state => state.session?.user.id);
  const [users, setUsers] = useState<InternalUser[]>([]);
  const [roles, setRoles] = useState<Role[]>(ALL_ROLES);
  const [roleDrafts, setRoleDrafts] = useState<Record<string, Role[]>>({});
  const [state, setState] = useState<'loading' | 'ready' | 'error'>('loading');
  const [error, setError] = useState<'denied' | 'unavailable' | null>(null);
  const [formError, setFormError] = useState<FormErrorKey | null>(null);
  const [notice, setNotice] = useState<'userCreated' | 'userCreatedPending' | 'userCreatedUnverified' | 'rolesSaved' | 'userDeactivated' | 'deactivationUnverified' | null>(null);
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const [deactivationTarget, setDeactivationTarget] = useState<string | null>(null);
  const pendingDeactivationId = useRef<string | null>(null);

  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [newRoles, setNewRoles] = useState<Role[]>(['recruiter']);

  const mutation = useRef<AbortController | null>(null);
  const pendingVerifyUserId = useRef<string | null>(null);
  useEffect(() => () => { mutation.current?.abort(); mutation.current = null; }, []);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([listUsers(controller.signal), listRoles(controller.signal)])
      .then(([loadedUsers, loadedRoles]) => {
        if (controller.signal.aborted) return;
        setUsers(loadedUsers);
        setRoles(loadedRoles);
        setRoleDrafts(Object.fromEntries(loadedUsers.map(item => [item.id, item.roles])));
        setError(null);
        setState('ready');
        if (pendingDeactivationId.current) {
          const inactive = loadedUsers.some(item => item.id === pendingDeactivationId.current && !item.active);
          setNotice(inactive ? 'userDeactivated' : 'deactivationUnverified');
          if (inactive) pendingDeactivationId.current = null;
        }
        if (pendingVerifyUserId.current) {
          const verified = loadedUsers.some(item => item.id === pendingVerifyUserId.current);
          if (verified) {
            pendingVerifyUserId.current = null;
            setNotice('userCreated');
          } else {
            setNotice('userCreatedUnverified');
          }
        }
      })
      .catch(reason => {
        if (controller.signal.aborted || (reason instanceof DOMException && reason.name === 'AbortError')) return;
        setError(reason instanceof UserManagementError && reason.kind === 'denied' ? 'denied' : 'unavailable');
        setState('error');
        if (pendingVerifyUserId.current) {
          setNotice('userCreatedPending');
        }
      });
    return () => controller.abort();
  }, [revision]);

  function refresh() {
    setDeactivationTarget(null);
    setState('loading');
    setError(null);
    setRevision(value => value + 1);
  }

  async function handleCreateUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (mutation.current || busy) return;

    const trimmedName = displayName.trim();
    const trimmedEmail = email.trim();
    const selectedRoles = normalizeRoles(newRoles);
    const emailValid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail) && trimmedEmail.length <= 254;
    const nameValid = trimmedName.length >= 1 && trimmedName.length <= 120;

    if (!nameValid || !emailValid || !validatePasswordBytes(password) || !selectedRoles.length) {
      pendingVerifyUserId.current = null;
      pendingDeactivationId.current = null;
      setFormError('invalidInput');
      setNotice(null);
      setPassword('');
      return;
    }

    const controller = new AbortController();
    mutation.current = controller;
    setBusy(true);
    pendingDeactivationId.current = null;
    pendingVerifyUserId.current = null;
    setFormError(null);
    setNotice(null);

    try {
      const created = await createUser({ email: trimmedEmail, display_name: trimmedName, password, roles: selectedRoles }, controller.signal);
      if (!controller.signal.aborted) {
        setDisplayName('');
        setEmail('');
        setNewRoles(['recruiter']);
        pendingVerifyUserId.current = created.id;
        refresh();
      }
    } catch (reason) {
      if (!controller.signal.aborted && !(reason instanceof DOMException && reason.name === 'AbortError')) {
        if (reason instanceof UserManagementError) {
          if (reason.kind === 'denied') {
            setError('denied');
            setState('error');
          } else if (reason.kind === 'conflict') {
            setFormError('duplicateEmail');
          } else if (reason.kind === 'invalid') {
            setFormError('invalidServer');
          } else {
            setFormError('mutationUnavailable');
          }
        } else {
          setFormError('mutationUnavailable');
        }
      }
    } finally {
      if (mutation.current === controller) {
        mutation.current = null;
        setBusy(false);
        setPassword('');
      }
    }
  }

  async function handleSaveRoles(target: InternalUser) {
    if (mutation.current || busy) return;
    const draft = normalizeRoles(roleDrafts[target.id] ?? []);
    if (!draft.length) {
      pendingVerifyUserId.current = null;
      pendingDeactivationId.current = null;
      setFormError('rolesRequired');
      setNotice(null);
      return;
    }

    const controller = new AbortController();
    mutation.current = controller;
    setBusy(true);
    pendingDeactivationId.current = null;
    pendingVerifyUserId.current = null;
    setFormError(null);
    setNotice(null);

    try {
      const updated = await replaceUserRoles(target.id, draft, controller.signal);
      if (controller.signal.aborted) return;

      const currentSession = useAuth.getState().session;
      if (currentSession && currentSession.user.id === updated.id) {
        useAuth.setState({ session: { ...currentSession, user: updated } });
      }

      const refreshedUser = await refreshSessionUser(controller.signal);
      if (controller.signal.aborted) return;

      if (isAdministrator(refreshedUser)) {
        setNotice('rolesSaved');
        refresh();
      }
    } catch (reason) {
      if (!controller.signal.aborted && !(reason instanceof DOMException && reason.name === 'AbortError')) {
        if (reason instanceof UserManagementError) {
          if (reason.kind === 'denied') {
            setError('denied');
            setState('error');
          } else if (reason.kind === 'missing') {
            setFormError('userMissing');
          } else if (reason.kind === 'invalid') {
            setFormError('invalidServer');
          } else {
            setFormError('mutationUnavailable');
          }
        } else {
          setFormError('mutationUnavailable');
        }
      }
    } finally {
      if (mutation.current === controller) {
        mutation.current = null;
        setBusy(false);
      }
    }
  }

  async function handleDeactivate(target: InternalUser) {
    const session = useAuth.getState().session;
    if (mutation.current || busy || !target.active || target.roles.includes('administrator') || target.id === session?.user.id) return;
    const controller = new AbortController();
    mutation.current = controller;
    setBusy(true);
    pendingVerifyUserId.current = null;
    pendingDeactivationId.current = null;
    setFormError(null);
    setNotice(null);
    try {
      const updated = await deactivateUser(target.id, controller.signal);
      if (controller.signal.aborted) return;
      setUsers(current => current.map(item => item.id === updated.id ? updated : item));
      pendingDeactivationId.current = updated.id;
      setNotice('userDeactivated');
      refresh();
    } catch (reason) {
      if (controller.signal.aborted || (reason instanceof DOMException && reason.name === 'AbortError')) return;
      if (reason instanceof UserManagementError && reason.kind === 'denied') {
        setError('denied');
        setState('error');
      } else if (reason instanceof UserManagementError && reason.kind === 'conflict') {
        setFormError('deactivationConflict');
        refresh();
      } else if (reason instanceof UserManagementError && reason.kind === 'missing') {
        setFormError('userMissing');
        refresh();
      } else {
        setFormError('deactivationUnavailable');
      }
    } finally {
      if (mutation.current === controller) {
        mutation.current = null;
        setBusy(false);
      }
    }
  }

  const denied = error === 'denied';

  return (
    <div className="panel-stack">
      <PageHeading title={t.heading} description={t.intro}>
        {!denied && (
          <Button secondary disabled={busy || state === 'loading'} onClick={refresh}>
            {t.refresh}
          </Button>
        )}
      </PageHeading>
      {!denied && <Notice>{t.liveNotice}</Notice>}
      {notice && <Notice role="status">{t[notice]}</Notice>}
      {error && <StatePanel kind={denied ? 'denied' : 'error'} message={denied ? t.denied : t.unavailable} />}
      {formError && <p role="alert" className="field-error">{t[formError]}</p>}

      {!denied && (
        <Panel>
          <h2>{t.createHeading}</h2>
          <form onSubmit={handleCreateUser} noValidate>
            <TextField
              id="user-display-name"
              label={t.displayName}
              maxLength={120}
              required
              value={displayName}
              onChange={event => setDisplayName(event.target.value)}
              disabled={busy}
            />
            <TextField
              id="user-email"
              label={t.email}
              type="email"
              maxLength={254}
              required
              value={email}
              onChange={event => setEmail(event.target.value)}
              disabled={busy}
            />
            <TextField
              id="user-password"
              label={t.password}
              type="password"
              autoComplete="new-password"
              minLength={12}
              maxLength={128}
              hint={t.passwordHint}
              required
              value={password}
              onChange={event => setPassword(event.target.value)}
              disabled={busy}
            />
            <fieldset className="form-field" disabled={busy}>
              <legend>{t.initialRoles}</legend>
              <div className="job-actions">
                {roles.map(role => (
                  <label key={role}>
                    <input
                      type="checkbox"
                      aria-label={`${t.initialRoles}: ${t.roleLabels[role]}`}
                      checked={newRoles.includes(role)}
                      onChange={event => setNewRoles(prev => toggleRole(prev, role, event.target.checked))}
                    />{' '}
                    {t.roleLabels[role]}
                  </label>
                ))}
              </div>
            </fieldset>
            <Button type="submit" disabled={busy}>
              {busy ? t.creating : t.createSubmit}
            </Button>
          </form>
        </Panel>
      )}

      {state === 'loading' && <StatePanel kind="loading" message={t.loading} />}

      {state === 'ready' && !denied && (
        <div className="panel-stack">
          <h2>{t.usersHeading}</h2>
          {!users.length && <StatePanel kind="empty" message={t.empty} />}
          {users.map(account => {
            const draft = roleDrafts[account.id] ?? account.roles;
            return (
              <Panel key={account.id}>
                <div className="section-heading">
                  <div>
                    <StatusBadge tone={account.active ? 'success' : 'warning'}>
                      {account.active ? t.active : t.inactive}
                    </StatusBadge>
                    <h3>{account.display_name || account.email}</h3>
                    <p className="muted">{account.email}</p>
                  </div>
                </div>
                <div className="job-actions">
                  {roles.map(role => (
                    <label key={role}>
                      <input
                        type="checkbox"
                        aria-label={`${t.roleLabels[role]} for ${account.email}`}
                        checked={draft.includes(role)}
                        disabled={busy}
                        onChange={event =>
                          setRoleDrafts(prev => ({
                            ...prev,
                            [account.id]: toggleRole(prev[account.id] ?? account.roles, role, event.target.checked),
                          }))
                        }
                      />{' '}
                      {t.roleLabels[role]}
                    </label>
                  ))}
                </div>
                <div className="form-actions account-actions">
                  <Button
                    disabled={busy}
                    onClick={() => handleSaveRoles(account)}
                    aria-label={`${t.saveRoles}: ${account.email}`}
                  >
                    {busy ? t.savingRoles : t.saveRoles}
                  </Button>
                  <Button
                    secondary
                    className="danger-button"
                    disabled={busy || !account.active || account.roles.includes('administrator') || account.id === currentUserId}
                    aria-label={`${t.deactivate}: ${account.email}`}
                    onClick={() => { setDeactivationTarget(account.id); setFormError(null); }}
                  >
                    {t.deactivate}
                  </Button>
                </div>
                {deactivationTarget === account.id && (
                  <fieldset className="form-field" disabled={busy}>
                    <legend>{t.deactivationHeading}: {account.email}</legend>
                    <p>{t.deactivationWarning}</p>
                    <div className="form-actions">
                      <Button className="danger-button" disabled={busy} onClick={() => handleDeactivate(account)}>{t.confirmDeactivation}</Button>
                      <Button secondary disabled={busy} onClick={() => setDeactivationTarget(null)}>{t.cancelDeactivation}</Button>
                    </div>
                  </fieldset>
                )}
              </Panel>
            );
          })}
        </div>
      )}
    </div>
  );
}
