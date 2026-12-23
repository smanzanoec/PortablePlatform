import React, { useState } from 'react';
import { Container, Title, Table, Button, Group, Card, Stack, Loader, Badge, Modal, Text, Checkbox, ScrollArea } from '@mantine/core';
import useSWR from 'swr';
import { fetcher, Recipe, api } from '../api/client';
import { notifyError } from '../utils/notify';
import { useNavigate } from 'react-router-dom';

const RecipeManager = () => {
  const navigate = useNavigate();
  const { data: recipes, mutate } = useSWR<Recipe[]>('/recipes', fetcher);
  const { data: suppressed } = useSWR<any[]>('/recipes/suppressed', fetcher);
  
  const [selected, setSelected] = useState<number[]>([]);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [deleteFiles, setDeleteFiles] = useState(false);
  const [working, setWorking] = useState(false);

  const isSuppressed = (r: Recipe) =>
    (suppressed || []).some((s: any) => s.directory === r.directory && s.xdl_file === r.xdl_file && s.json_file === r.json_file);

  const toggleSelect = (id: number) => {
    setSelected(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);
  };

  const doDelete = async () => {
    if (!recipes) return;
    setWorking(true);
    try {
      for (const id of selected) {
        await api.deleteRecipe(id, deleteFiles);
      }
      await mutate();
      setSelected([]);
      setConfirmOpen(false);
    } catch (e) {
      notifyError('Delete failed', e);
    } finally {
      setWorking(false);
    }
  };

  const doSuppress = async (r: Recipe) => {
    try {
      await api.suppressRecipe(r.directory, r.xdl_file, r.json_file);
      await mutate();
    } catch (e) {
      notifyError('Suppress failed', e);
    }
  };

  const doUnsuppress = async (r: Recipe) => {
    try {
      await api.unsuppressRecipe(r.directory, r.xdl_file, r.json_file);
      await mutate();
    } catch (e) {
      notifyError('Unsuppress failed', e);
    }
  };

  if (!recipes) return <Loader />;

  return (
    <Container size="xl" py="xl">
      <Group justify="space-between" mb="lg">
        <Title order={2}>Recipe Manager</Title>
        <Button variant="outline" onClick={() => navigate('/operations')}>Back</Button>
      </Group>

      <Card withBorder shadow="sm">
        <Stack>
          <Group justify="space-between">
            <Group>
              <Button variant="default" disabled={selected.length === 0} onClick={() => setConfirmOpen(true)}>
                Delete Selected
              </Button>
              <Badge color="gray" variant="light">Selected: {selected.length}</Badge>
            </Group>
            <Button variant="light" onClick={() => mutate()}>Refresh</Button>
          </Group>

          <ScrollArea h={500}>
            <Table striped withTableBorder withColumnBorders>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Sel</Table.Th>
                  <Table.Th>Name</Table.Th>
                  <Table.Th>Directory</Table.Th>
                  <Table.Th>XDL</Table.Th>
                  <Table.Th>JSON</Table.Th>
                  <Table.Th>Actions</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {recipes.map(r => (
                  <Table.Tr key={r.id}>
                    <Table.Td>
                      <Checkbox checked={selected.includes(r.id)} onChange={() => toggleSelect(r.id)} />
                    </Table.Td>
                    <Table.Td>{r.name}</Table.Td>
                    <Table.Td>{r.directory}</Table.Td>
                    <Table.Td>{r.xdl_file}</Table.Td>
                    <Table.Td>{r.json_file}</Table.Td>
                    <Table.Td>
                      <Group>
                        {isSuppressed(r) ? (
                          <>
                            <Badge color="orange">Suppressed</Badge>
                            <Button size="xs" variant="default" onClick={() => doUnsuppress(r)}>Unsuppress</Button>
                          </>
                        ) : (
                          <Button size="xs" variant="default" onClick={() => doSuppress(r)}>Suppress</Button>
                        )}
                        <Button size="xs" color="red" variant="outline" onClick={() => { setSelected([r.id]); setConfirmOpen(true); }}>
                          Delete
                        </Button>
                      </Group>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea>
        </Stack>
      </Card>

      <Modal opened={confirmOpen} onClose={() => setConfirmOpen(false)} title="Confirm Deletion" centered>
        <Stack>
          <Text>
            This will remove the selected recipes from the database.
          </Text>
          <Checkbox 
            label="Also delete XDL and JSON files from disk (bundle folders unaffected)"
            checked={deleteFiles}
            onChange={(e) => setDeleteFiles(e.currentTarget.checked)}
          />
          <Text c="red">Are you sure you want to continue?</Text>
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setConfirmOpen(false)}>Cancel</Button>
            <Button color="red" loading={working} onClick={doDelete}>Delete</Button>
          </Group>
        </Stack>
      </Modal>
    </Container>
  );
};

export default RecipeManager;
