import React from 'react';
import { Container, Title, Card, Text, Group, Grid, Stack, ThemeIcon, Button } from '@mantine/core';
import { IconCode, IconApi, IconDeviceDesktopAnalytics } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';

const Operations = () => {
  const navigate = useNavigate();

  return (
    <Container size="xl" py="xl">
      <Group justify="space-between" mb="xl">
        <Title order={2}>Platform Operations</Title>
        <Button variant="outline" onClick={() => navigate('/')}>Back Home</Button>
      </Group>

      <Grid gutter="xl">
        <Grid.Col span={{ base: 12, md: 4 }}>
          <MenuCard 
            title="XDL Controller" 
            description="Directly execute and validate XDL scripts"
            icon={<IconCode size={40} />}
            onClick={() => navigate('/operations/xdl')}
          />
        </Grid.Col>

        <Grid.Col span={{ base: 12, md: 4 }}>
          <MenuCard 
            title="Chemputer API" 
            description="Interact with the low-level Chemputer API"
            icon={<IconApi size={40} />}
            onClick={() => navigate('/operations/chemputer')}
          />
        </Grid.Col>

        <Grid.Col span={{ base: 12, md: 4 }}>
          <MenuCard 
            title="Serial Labware" 
            description="Direct communication with hardware devices"
            icon={<IconDeviceDesktopAnalytics size={40} />}
            onClick={() => navigate('/operations/serial')}
          />
        </Grid.Col>
      </Grid>
    </Container>
  );
};

const MenuCard = ({ title, description, icon, onClick }: { title: string, description: string, icon: React.ReactNode, onClick: () => void }) => {
    return (
        <Card 
            shadow="sm" 
            padding="xl" 
            radius="md" 
            withBorder 
            style={{ cursor: 'pointer', height: '100%' }}
            onClick={onClick}
            className="menu-card"
        >
            <Stack align="center" gap="md">
                <ThemeIcon size={80} radius="xl" variant="light" color="blue">
                    {icon}
                </ThemeIcon>
                <Stack gap={0} align="center">
                    <Text fw={700} size="lg">{title}</Text>
                    <Text c="dimmed" ta="center">{description}</Text>
                </Stack>
            </Stack>
        </Card>
    );
};

export default Operations;
