import React, { useRef, useState } from 'react';
import { ActionIcon, Badge, Button, Card, Center, Code, Group, NumberInput, ScrollArea, Stack, Switch, Table, Text, TextInput, ThemeIcon, Title } from '@mantine/core';
import { IconCircle, IconDeviceFloppy, IconFilter, IconFlask, IconLink, IconPlus, IconSettings, IconSnowflake, IconTestPipe, IconTrash, IconX } from '@tabler/icons-react';
import type { Graph, GraphLink, GraphNode } from '../api/client';

/** SVG view and editor for a Chemputer graph (nodes = hardware, links = tubing). */
const GraphEditor = ({ 
    data, 
    selectedNode: _selectedNode,
    onSelectNode,
    onSave
}: { 
    data: Graph,
    selectedNode: GraphNode | null,
    onSelectNode: (n: GraphNode | null) => void,
    onSave: (data: Graph) => void
}) => {
    const [localData, setLocalData] = useState<Graph>(data);
    const [editMode, setEditMode] = useState(false);
    const [currentNode, setCurrentNode] = useState<GraphNode | null>(null);
    
    // Dragging State
    const [draggingNode, setDraggingNode] = useState<string | null>(null);
    const svgRef = useRef<SVGSVGElement>(null);

    // Linking State
    const [linkingSource, setLinkingSource] = useState<GraphNode | null>(null);

    // Determine bounds
    const nodes = localData.nodes || [];
    const links = localData.links || [];
    
    // Calculate ViewBox (static based on initial or dynamic?)
    // Making it dynamic allows expansion when dragging out of bounds
    const xs = nodes.map((n: GraphNode) => n.x);
    const ys = nodes.map((n: GraphNode) => n.y);
    const minX = Math.min(...xs) - 100;
    const maxX = Math.max(...xs) + 100;
    const minY = Math.min(...ys) - 100;
    const maxY = Math.max(...ys) + 100;
    const width = maxX - minX;
    const height = maxY - minY;

    // Icon Mapping - Using lighter colors for dark background
    const getIcon = (type: unknown) => {
        switch(String(type ?? '').toLowerCase()) {
            case 'pump': return <IconSettings size={24} color="#FFD43B" />; // Yellow/Orange
            case 'flask': return <IconFlask size={24} color="#66D9E8" />; // Cyan
            case 'waste': return <IconTrash size={24} color="#FF8787" />; // Light Red
            case 'reactor': return <IconTestPipe size={24} color="#E599F7" />; // Light Purple
            case 'chiller': return <IconSnowflake size={24} color="#A5D8FF" />; // Light Blue
            case 'separator': return <IconFilter size={24} color="#63E6BE" />; // Teal
            case 'cartridge': 
            case 'filter': return <IconFilter size={24} color="#96F2D7" />; // Mint
            default: return <IconCircle size={24} color="#ADB5BD" />; // Light Gray
        }
    };

    // --- Drag & Drop Handlers ---
    
    const getSVGPoint = (e: React.MouseEvent) => {
        if (!svgRef.current) return { x: 0, y: 0 };
        const pt = svgRef.current.createSVGPoint();
        pt.x = e.clientX;
        pt.y = e.clientY;
        return pt.matrixTransform(svgRef.current.getScreenCTM()?.inverse());
    };

    const handleMouseDown = (node: GraphNode, e: React.MouseEvent) => {
        if (!editMode) {
            handleNodeClick(node);
            return;
        }
        e.stopPropagation();
        
        // If linking mode
        if (linkingSource) {
            if (linkingSource.id === node.id) {
                setLinkingSource(null); // Cancel
            } else {
                // Create Link
                createLink(linkingSource, node);
                setLinkingSource(null);
            }
            return;
        }

        // Start Drag
        setDraggingNode(node.id);
        handleNodeClick(node);
    };

    const handleMouseMove = (e: React.MouseEvent) => {
        if (!editMode || !draggingNode) return;
        const pt = getSVGPoint(e);
        
        setLocalData((prev: Graph) => ({
            ...prev,
            nodes: prev.nodes.map((n: GraphNode) => {
                if (n.id === draggingNode) {
                    return { ...n, x: pt.x, y: pt.y };
                }
                return n;
            })
        }));
        
        // Update current node selection if it's the one being dragged
        if (currentNode && currentNode.id === draggingNode) {
            setCurrentNode((prev) => (prev ? { ...prev, x: pt.x, y: pt.y } : prev));
        }
    };

    const handleMouseUp = () => {
        setDraggingNode(null);
    };

    // --- Linking Logic ---

    const startLinking = () => {
        setLinkingSource(currentNode);
    };

    const createLink = (source: GraphNode, target: GraphNode) => {
        // Simple prompt for port for now
        // In a real app, this would be a modal
        const defaultPort = "(1,1)"; 
        const newLink = {
            source: source.id,
            target: target.id,
            port: defaultPort
        };
        setLocalData((prev: Graph) => ({
            ...prev,
            links: [...prev.links, newLink]
        }));
    };

    const updateLinkPort = (linkToUpdate: GraphLink, newPort: string) => {
        setLocalData((prev: Graph) => ({
            ...prev,
            links: prev.links.map((l: GraphLink) => l === linkToUpdate ? { ...l, port: newPort } : l)
        }));
    };

    const deleteLink = (linkToDelete: GraphLink) => {
        if (confirm("Are you sure you want to delete this connection?")) {
            setLocalData((prev: Graph) => ({
                ...prev,
                links: prev.links.filter((l: GraphLink) => l !== linkToDelete)
            }));
        }
    };

    // --- Selection & Editing ---

    const handleNodeClick = (node: GraphNode) => {
        onSelectNode(node);
        setCurrentNode({ ...node }); // Create copy for editing
    };

    const updateNodeField = (key: string, val: unknown) => {
        if (!currentNode) return;
        setCurrentNode((prev) => (prev ? { ...prev, [key]: val } : prev));
    };

    const saveNodeChanges = () => {
        if (!currentNode) return;
        const newNodes = nodes.map((n: GraphNode) => n.id === currentNode.id ? currentNode : n);
        const newData = { ...localData, nodes: newNodes };
        setLocalData(newData);
        onSelectNode(currentNode); 
    };

    const deleteNode = () => {
        if (!currentNode) return;
        if (!confirm(`Are you sure you want to delete node "${currentNode.name}"? This will also remove connected links.`)) return;

        const nodeId = currentNode.id;
        const internalId = currentNode.internalId;

        setLocalData((prev: Graph) => {
            const newNodes = prev.nodes.filter((n: GraphNode) => n.id !== nodeId);
            const newLinks = prev.links.filter((l: GraphLink) => {
                const isConnected = 
                    l.source === nodeId || l.target === nodeId ||
                    (internalId && (l.sourceInternal === internalId || l.targetInternal === internalId));
                return !isConnected;
            });
            return { ...prev, nodes: newNodes, links: newLinks };
        });

        setCurrentNode(null);
        onSelectNode(null);
        setLinkingSource(null);
    };

    const addChemputerFlask = () => {
        const id = `flask_${Date.now()}`;
        const newNode = {
            id,
            type: 'flask',
            class: 'ChemputerFlask',
            name: id,
            label: id,
            x: minX + 50,
            y: minY + 50,
            internalId: Math.max(...nodes.map((n: GraphNode) => n.internalId || 0)) + 1,
            current_volume: 100,
            max_volume: 100,
            can_filter: false,
            buffer_flask: false
        };
        const newData = { ...localData, nodes: [...nodes, newNode] };
        setLocalData(newData);
        handleNodeClick(newNode);
    };

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: '85vh', gap: '1rem' }}>
            {/* Toolbar */}
            <Group justify="space-between">
                <Group>
                    <Switch label="Edit Mode" checked={editMode} onChange={(e) => setEditMode(e.currentTarget.checked)} />
                    {editMode && (
                        <>
                            <Button leftSection={<IconPlus size={16}/>} size="xs" onClick={addChemputerFlask}>Add Flask</Button>
                            {linkingSource && (
                                <Badge color="orange" size="lg">Select a node to connect {linkingSource.name} to...</Badge>
                            )}
                        </>
                    )}
                </Group>
                <Button 
                    leftSection={<IconDeviceFloppy size={16}/>} 
                    color="blue" 
                    onClick={() => onSave(localData)}
                    disabled={!editMode}
                >
                    Save Graph
                </Button>
            </Group>

            <div style={{ display: 'flex', flex: 1, gap: '1rem', minHeight: 0 }}>
                {/* Left: SVG Canvas */}
                <Card withBorder style={{ flex: 1, padding: 0, overflow: 'hidden', position: 'relative', backgroundColor: '#f8f9fa' }}>
                    <svg 
                        ref={svgRef}
                        viewBox={`${minX} ${minY} ${width} ${height}`} 
                        style={{ width: '100%', height: '100%', cursor: editMode ? (linkingSource ? 'crosshair' : 'grab') : 'default' }}
                        onMouseMove={handleMouseMove}
                        onMouseUp={handleMouseUp}
                        onMouseLeave={handleMouseUp}
                    >
                        {/* Links */}
                        {links.map((link: GraphLink, i: number) => {
                            const sNode = nodes.find((n: GraphNode) => n.id === link.source) || nodes.find((n: GraphNode) => n.internalId === link.sourceInternal);
                            const tNode = nodes.find((n: GraphNode) => n.id === link.target) || nodes.find((n: GraphNode) => n.internalId === link.targetInternal);
                            
                            if (!sNode || !tNode) return null;

                            // Parse Port: "(A,B)" -> A is source port, B is target port
                            let srcPort = "";
                            let tgtPort = "";
                            if (link.port) {
                                const match = link.port.match(/\(([^,]*),([^,]*)\)/);
                                if (match) {
                                    srcPort = match[1];
                                    tgtPort = match[2];
                                }
                            }

                            // Calculate label positions (interpolate)
                            const lerp = (v0: number, v1: number, t: number) => v0 + t * (v1 - v0);
                            const sX = lerp(sNode.x, tNode.x, 0.25);
                            const sY = lerp(sNode.y, tNode.y, 0.25);
                            const tX = lerp(sNode.x, tNode.x, 0.75);
                            const tY = lerp(sNode.y, tNode.y, 0.75);

                            return (
                                <g key={i}>
                                    <line 
                                        x1={sNode.x} y1={sNode.y}
                                        x2={tNode.x} y2={tNode.y}
                                        stroke="#ccc"
                                        strokeWidth="2"
                                    />
                                    {/* Source Port Label */}
                                    {srcPort && (
                                        <g transform={`translate(${sX}, ${sY})`}>
                                            <rect x="-8" y="-8" width="16" height="16" fill="white" stroke="#adb5bd" rx="4" />
                                            <text x="0" y="4" textAnchor="middle" fontSize="10" fill="black" style={{ pointerEvents: 'none' }}>{srcPort}</text>
                                        </g>
                                    )}
                                    {/* Target Port Label */}
                                    {tgtPort && (
                                        <g transform={`translate(${tX}, ${tY})`}>
                                            <rect x="-8" y="-8" width="16" height="16" fill="white" stroke="#adb5bd" rx="4" />
                                            <text x="0" y="4" textAnchor="middle" fontSize="10" fill="black" style={{ pointerEvents: 'none' }}>{tgtPort}</text>
                                        </g>
                                    )}
                                </g>
                            );
                        })}

                        {/* Nodes */}
                        {nodes.map((node: GraphNode) => (
                            <g 
                                key={node.id} 
                                transform={`translate(${node.x}, ${node.y})`} 
                                onMouseDown={(e) => handleMouseDown(node, e)}
                                style={{ cursor: editMode ? 'grab' : 'pointer' }}
                            >
                                <circle r="25" fill="transparent" /> 
                                <circle 
                                    r="20" 
                                    fill="#1c2e4a" 
                                    stroke={currentNode?.id === node.id ? '#228be6' : '#dee2e6'} 
                                    strokeWidth={currentNode?.id === node.id ? 3 : 1}
                                />
                                <foreignObject x="-12" y="-12" width="24" height="24" style={{ pointerEvents: 'none' }}>
                                    {getIcon(node.type)}
                                </foreignObject>
                                <text y="35" textAnchor="middle" fontSize="12" fill="#495057" style={{ pointerEvents: 'none' }}>
                                    {node.label || node.name}
                                </text>
                            </g>
                        ))}
                    </svg>
                    <Text size="xs" c="dimmed" style={{ position: 'absolute', bottom: 10, right: 10 }}>
                        {editMode ? "Drag nodes to move. Use 'Connect' to link." : "Click a node to view details"}
                    </Text>
                </Card>

                {/* Right: Details Panel */}
                <Card withBorder style={{ width: '350px', display: 'flex', flexDirection: 'column' }}>
                    <Group justify="space-between" mb="md">
                        <Title order={4}>Node Details</Title>
                        {currentNode && <ActionIcon variant="subtle" onClick={() => { onSelectNode(null); setCurrentNode(null); setLinkingSource(null); }}><IconX size={16}/></ActionIcon>}
                    </Group>
                    
                    {currentNode ? (
                        <ScrollArea style={{ flex: 1 }}>
                            <Stack gap="sm">
                                <Group>
                                    <ThemeIcon size="lg" variant="filled" color="dark">{getIcon(currentNode.type)}</ThemeIcon>
                                    <div>
                                        <Text fw={700}>{currentNode.name}</Text>
                                        <Badge size="sm">{currentNode.type}</Badge>
                                    </div>
                                </Group>

                                {editMode ? (
                                    <>
                                        <Button 
                                            variant="light" 
                                            color="orange" 
                                            leftSection={<IconLink size={16}/>}
                                            onClick={startLinking}
                                            disabled={!!linkingSource}
                                        >
                                            {linkingSource ? "Select Target Node..." : "Connect to..."}
                                        </Button>

                                        <TextInput label="Name" value={currentNode.name} onChange={(e) => updateNodeField('name', e.target.value)} />
                                        <TextInput label="Type" value={currentNode.type} onChange={(e) => updateNodeField('type', e.target.value)} />
                                        <NumberInput label="X" value={currentNode.x} onChange={(v) => updateNodeField('x', v)} />
                                        <NumberInput label="Y" value={currentNode.y} onChange={(v) => updateNodeField('y', v)} />
                                        
                                        {/* Dynamic Fields */}
                                        {Object.entries(currentNode).map(([key, val]) => {
                                            if (['id', 'name', 'type', 'x', 'y', 'internalId', 'customProperties', 'label'].includes(key)) return null;
                                            if (typeof val === 'object') return null;
                                            return (
                                                <TextInput 
                                                    key={key} 
                                                    label={key} 
                                                    value={String(val)} 
                                                    onChange={(e) => updateNodeField(key, e.target.value)} 
                                                />
                                            );
                                        })}
                                        
                                        <Button mt="md" fullWidth onClick={saveNodeChanges}>Apply Changes to Graph</Button>

                                        <Text fw={700} mt="lg">Connections</Text>
                                        {links.filter((l: GraphLink) => l.source === currentNode.id || l.target === currentNode.id || l.sourceInternal === currentNode.internalId || l.targetInternal === currentNode.internalId).map((link: GraphLink, idx: number) => {
                                            const isSource = link.source === currentNode.id || link.sourceInternal === currentNode.internalId;
                                            const otherId = isSource ? (link.target || link.targetInternal) : (link.source || link.sourceInternal);
                                            const otherNode = nodes.find((n: GraphNode) => n.id === otherId || n.internalId === otherId);
                                            
                                            return (
                                                <Group key={idx} mb="xs" align="center">
                                                    <Text size="xs" style={{ flex: 1 }}>
                                                        {isSource ? 'To' : 'From'}: {otherNode?.name || otherId}
                                                    </Text>
                                                    <TextInput 
                                                        size="xs" 
                                                        w={80} 
                                                        value={link.port || ""} 
                                                        onChange={(e) => updateLinkPort(link, e.target.value)}
                                                        placeholder="(S,T)"
                                                    />
                                                    <ActionIcon color="red" variant="subtle" size="sm" onClick={() => deleteLink(link)}>
                                                        <IconTrash size={14} />
                                                    </ActionIcon>
                                                </Group>
                                            )
                                        })}
                                        {links.filter((l: GraphLink) => l.source === currentNode.id || l.target === currentNode.id).length === 0 && (
                                            <Text size="xs" c="dimmed">No connections.</Text>
                                        )}

                                        <Button 
                                            mt="xl" 
                                            color="red" 
                                            variant="outline" 
                                            fullWidth 
                                            leftSection={<IconTrash size={16}/>}
                                            onClick={deleteNode}
                                        >
                                            Delete Node
                                        </Button>

                                    </>
                                ) : (
                                    <>
                                        <Table striped withTableBorder withColumnBorders>
                                            <Table.Tbody>
                                                {Object.entries(currentNode).map(([key, val]) => {
                                                    if (['x', 'y', 'internalId', 'customProperties'].includes(key)) return null;
                                                    if (typeof val === 'object') return null;
                                                    return (
                                                        <Table.Tr key={key}>
                                                            <Table.Td fw={500} style={{ width: '40%' }}>{key}</Table.Td>
                                                            <Table.Td style={{ wordBreak: 'break-word' }}>{String(val)}</Table.Td>
                                                        </Table.Tr>
                                                    );
                                                })}
                                            </Table.Tbody>
                                        </Table>

                                        {currentNode.customProperties && (
                                            <>
                                                <Text fw={700} mt="sm">Custom Properties</Text>
                                                <Code block>{JSON.stringify(currentNode.customProperties, null, 2)}</Code>
                                            </>
                                        )}
                                    </>
                                )}
                            </Stack>
                        </ScrollArea>
                    ) : (
                        <Center style={{ height: '100%' }}>
                            <Text c="dimmed" ta="center">Select a node to view/edit properties.</Text>
                        </Center>
                    )}
                </Card>
            </div>
        </div>
    );
}

export default GraphEditor;
