import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Container, Loader, Button, Group } from '@mantine/core';
import ExperimentView from '../components/ExperimentView';

const ExperimentDetails = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  if (!id) return <Container><Loader /></Container>;

  return (
    <Container size="xl" py="xl">
        <Group mb="lg">
            <Button variant="outline" onClick={() => navigate('/history')}>Back to History</Button>
        </Group>
        <ExperimentView experimentId={id} />
    </Container>
  );
};

export default ExperimentDetails;
