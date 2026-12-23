import { Text, Title } from '@mantine/core';
import digitalChemistryLogo from '../assets/digital_chemistry.png';
import { Link } from 'react-router-dom';

const About = () => {
  return (
    <>
      <div>
        <img src={digitalChemistryLogo} className="logo" alt="Digital Chemistry logo" />
      </div>
      <Title order={1}>About</Title>
      <div className="card">
        <Text>This is the about page.</Text>
        <Link to="/">Go to home</Link>
      </div>
    </>
  );
};

export default About;
