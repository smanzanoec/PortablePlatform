import React, { useState, useMemo } from 'react';
import useSWR from 'swr';
import { Table, Title, Container, Button, Group, Text, Badge, Card, Loader, Center, TextInput, UnstyledButton } from '@mantine/core';
import { useNavigate } from 'react-router-dom';
import { fetcher, Experiment, api } from '../api/client';
import { statusColor } from '../utils/status';
import dayjs from 'dayjs';
import { Link } from 'react-router-dom';
import { IconSearch, IconChevronUp, IconChevronDown, IconSelector } from '@tabler/icons-react';

interface SortConfig {
  key: keyof Experiment | null;
  direction: 'asc' | 'desc';
}

const ExperimentHistory = () => {
  const navigate = useNavigate();
  const { data: experiments, error, mutate } = useSWR<Experiment[]>('/experiments', fetcher);
  
  // State for filtering and sorting
  const [searchQuery, setSearchQuery] = useState('');
  const [sortConfig, setSortConfig] = useState<SortConfig>({ key: 'start_time', direction: 'desc' });

  const handleScan = async () => {
    await api.scan();
    mutate();
  };

  const handleSort = (key: keyof Experiment) => {
    let direction: 'asc' | 'desc' = 'asc';
    if (sortConfig.key === key && sortConfig.direction === 'asc') {
      direction = 'desc';
    }
    setSortConfig({ key, direction });
  };

  // Filter and Sort Logic
  const processedData = useMemo(() => {
    if (!experiments) return [];

    // 1. Filter
    let filtered = experiments;
    if (searchQuery) {
      const lowerQuery = searchQuery.toLowerCase();
      filtered = experiments.filter(exp => 
        exp.name.toLowerCase().includes(lowerQuery) || 
        exp.project_path.toLowerCase().includes(lowerQuery) ||
        exp.id.toString().includes(lowerQuery)
      );
    }

    // 2. Sort (on a copy: sorting SWR's cached array in place corrupts it)
    const key = sortConfig.key;
    if (key) {
      const dir = sortConfig.direction === 'asc' ? 1 : -1;
      filtered = [...filtered].sort((a, b) => {
        const aValue = a[key] ?? '';
        const bValue = b[key] ?? '';
        if (aValue < bValue) return -dir;
        if (aValue > bValue) return dir;
        return 0;
      });
    }

    return filtered;
  }, [experiments, searchQuery, sortConfig]);

  // Sort Icon Helper
  const SortIcon = ({ column }: { column: keyof Experiment }) => {
    if (sortConfig.key !== column) return <IconSelector size={14} style={{ opacity: 0.3 }} />;
    return sortConfig.direction === 'asc' ? <IconChevronUp size={14} /> : <IconChevronDown size={14} />;
  };

  // Sortable Header Helper
  const Th = ({ children, column }: { children: React.ReactNode, column: keyof Experiment }) => (
    <Table.Th>
      <UnstyledButton onClick={() => handleSort(column)} style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, fontSize: '12px' }}>
        {children}
        <SortIcon column={column} />
      </UnstyledButton>
    </Table.Th>
  );

  const renderContent = () => {
    if (error) {
      return (
        <Center p="xl">
          <Text c="red">Failed to load experiments</Text>
        </Center>
      );
    }

    if (!experiments) {
      return (
        <Center p="xl">
          <Loader />
        </Center>
      );
    }

    if (experiments.length === 0) {
      return (
        <Center p="xl">
          <Text c="dimmed">No experiments found. Run a scan to find existing logs.</Text>
        </Center>
      );
    }

    if (processedData.length === 0) {
        return (
            <Center p="xl">
                <Text c="dimmed">No matching experiments found.</Text>
            </Center>
        );
    }

    const rows = processedData.map((exp) => (
      <Table.Tr key={exp.id}>
        <Table.Td>{exp.id}</Table.Td>
        <Table.Td>
          <Link to={`/experiments/${exp.id}`} style={{ textDecoration: 'none', color: 'inherit', fontWeight: 500 }}>
            {exp.name}
          </Link>
        </Table.Td>
        <Table.Td>{dayjs.unix(exp.start_time).format('YYYY-MM-DD HH:mm:ss')}</Table.Td>
        <Table.Td>
          <Badge color={statusColor(exp.status)}>{exp.status}</Badge>
        </Table.Td>
        <Table.Td>{exp.project_path}</Table.Td>
      </Table.Tr>
    ));

    return (
      <Table striped highlightOnHover>
        <Table.Thead>
          <Table.Tr>
            <Th column="id">ID</Th>
            <Th column="name">Name</Th>
            <Th column="start_time">Start Time</Th>
            <Th column="status">Status</Th>
            <Th column="project_path">Project Path</Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>{rows}</Table.Tbody>
      </Table>
    );
  };

  return (
    <Container size="xl" py="xl">
      <Group justify="space-between" mb="lg">
        <Title order={2}>Experiment Dashboard</Title>
        <Group>
            <Button variant="outline" onClick={() => navigate('/')}>Cancel / Back</Button>
            <Button onClick={handleScan}>Refresh / Scan</Button>
        </Group>
      </Group>

      <Card withBorder>
        <Group mb="md">
            <TextInput 
                placeholder="Search experiments..." 
                leftSection={<IconSearch size={16} />}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{ flex: 1 }}
            />
        </Group>
        {renderContent()}
      </Card>
    </Container>
  );
};

export default ExperimentHistory;
