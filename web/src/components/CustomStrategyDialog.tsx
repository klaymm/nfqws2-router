import { useState, type FormEvent } from 'react';
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  TextField,
  Typography,
} from '@mui/material';

import {
  api,
  useStrategyConfig,
  type StrategyConfig,
  type StrategyInfo,
} from '@/api/client';

import { ConfirmationDialog } from '@/components/ConfirmationDialog';

import { useTranslation } from '@/hooks/useTranslation';

const namePattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const portsPattern = /^[0-9]+(?::[0-9]+)?(?:,[0-9]+(?::[0-9]+)?)*$/;

type DialogProps = {
  strategy: StrategyInfo;
  active: boolean;
  busy: boolean;
  onClose: VoidFunction;
  onChange: (id: string) => Promise<void>;
};

export const CustomStrategyDialog = (props: DialogProps) => {
  const { t } = useTranslation();
  const query = useStrategyConfig(props.strategy.id);

  if (query.isSuccess && query.data.status === 0) {
    return <StrategyForm {...props} config={query.data} />;
  }

  return (
    <Dialog
      open
      onClose={props.onClose}
      fullWidth
      maxWidth="md"
      aria-labelledby="custom-strategy-title"
    >
      <DialogTitle id="custom-strategy-title">
        {t('strategy.custom.title')}
      </DialogTitle>
      <DialogContent>
        {query.isPending ? (
          <CircularProgress
            size={24}
            aria-label={t('strategy.custom.loading')}
          />
        ) : (
          <Alert severity="error">{t('strategy.custom.load_error')}</Alert>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={props.onClose}>{t('common.close')}</Button>
      </DialogActions>
    </Dialog>
  );
};

function StrategyForm({
  strategy,
  active,
  busy,
  config,
  onClose,
  onChange,
}: DialogProps & { config: StrategyConfig }) {
  const { t } = useTranslation();
  const editing = Boolean(strategy.custom);
  const [name, setName] = useState(editing ? strategy.title : '');
  const [tcp, setTcp] = useState(config.tcp);
  const [udp, setUdp] = useState(config.udp);
  const [args, setArgs] = useState(config.args);
  const [pending, setPending] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [error, setError] = useState('');

  const valid =
    namePattern.test(name) &&
    portsPattern.test(tcp) &&
    portsPattern.test(udp) &&
    args.trim().length > 0;
  const changed =
    !editing ||
    tcp !== config.tcp ||
    udp !== config.udp ||
    args !== config.args;
  const id = editing ? strategy.id : 'custom-' + name;

  const submit = async (remove = false) => {
    setPending(true);
    setError('');
    const result = await (
      remove
        ? api('strategy_delete', { id })
        : api(editing ? 'strategy_save' : 'strategy_create', {
            id,
            tcp,
            udp,
            args,
          })
    ).catch(() => null);
    if (result?.status === 0) {
      await onChange(remove ? '' : id);
      return;
    }
    setError(
      result?.output?.filter(Boolean).join('\n') ||
        (result
          ? t('strategy.custom.operation_error')
          : t('system.no_connection')),
    );
    setPending(false);
  };

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!busy && !pending && valid && changed) {
      void submit();
    }
  };

  return (
    <>
      <Dialog
        open
        onClose={() => {
          if (!pending) onClose();
        }}
        fullWidth
        maxWidth="md"
        aria-labelledby="custom-strategy-title"
      >
        <Box
          component="form"
          onSubmit={onSubmit}
          sx={{ display: 'flex', flexDirection: 'column', minHeight: 0 }}
        >
          <DialogTitle id="custom-strategy-title">
            {t(editing ? 'strategy.custom.edit' : 'strategy.custom.title')}
          </DialogTitle>
          <DialogContent>
            <Stack spacing={2} sx={{ pt: 1 }}>
              <TextField
                autoFocus={!editing}
                label={t('strategy.custom.name')}
                value={name}
                disabled={pending}
                required
                error={Boolean(name) && !namePattern.test(name)}
                helperText={
                  !editing ? t('strategy.custom.name_help') : undefined
                }
                onChange={(event) => setName(event.target.value)}
                slotProps={{ htmlInput: { maxLength: 40, readOnly: editing } }}
              />
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                <TextField
                  label={t('strategy.custom.tcp')}
                  value={tcp}
                  onChange={(event) => setTcp(event.target.value)}
                  disabled={pending}
                  required
                  fullWidth
                  error={Boolean(tcp) && !portsPattern.test(tcp)}
                  slotProps={{ htmlInput: { maxLength: 91 } }}
                />
                <TextField
                  label={t('strategy.custom.udp')}
                  value={udp}
                  onChange={(event) => setUdp(event.target.value)}
                  disabled={pending}
                  required
                  fullWidth
                  error={Boolean(udp) && !portsPattern.test(udp)}
                  slotProps={{ htmlInput: { maxLength: 91 } }}
                />
              </Stack>
              <Typography variant="body2" color="text.secondary">
                {t('strategy.custom.ports_help')}
              </Typography>
              <TextField
                label={t('strategy.custom.args')}
                helperText={t('strategy.custom.args_help')}
                value={args}
                onChange={(event) => setArgs(event.target.value)}
                disabled={pending}
                multiline
                required
                minRows={8}
                maxRows={14}
                slotProps={{
                  htmlInput: { maxLength: 32768, spellCheck: false },
                  input: { sx: { fontFamily: 'monospace', fontSize: 13 } },
                }}
              />
              {error && (
                <Alert severity="error">
                  <Box
                    sx={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}
                  >
                    {error}
                  </Box>
                </Alert>
              )}
            </Stack>
          </DialogContent>
          <DialogActions>
            {editing && !active && (
              <Button
                color="error"
                disabled={pending || busy}
                onClick={() => setConfirmDelete(true)}
              >
                {t('strategy.custom.delete')}
              </Button>
            )}
            <Box flex={1} />
            <Button disabled={pending} onClick={onClose}>
              {t('common.close')}
            </Button>
            <Button
              type="submit"
              variant="contained"
              loading={pending}
              disabled={!valid || !changed || busy || pending}
            >
              {t(
                editing && active
                  ? 'strategy.custom.save_apply'
                  : 'common.save',
              )}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>
      <ConfirmationDialog
        title={t('strategy.custom.confirm_delete')}
        description={strategy.title}
        open={confirmDelete}
        onClose={() => setConfirmDelete(false)}
        onSubmit={() => void submit(true)}
      />
    </>
  );
}
