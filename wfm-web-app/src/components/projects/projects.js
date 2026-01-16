// This file contains the JavaScript functionality for the projects component, managing project data and interactions.

import React, { useState, useEffect } from 'react';

const Projects = () => {
    const [projects, setProjects] = useState([]);

    useEffect(() => {
        // Fetch project data from an API or local source
        const fetchProjects = async () => {
            try {
                const response = await fetch('/api/projects'); // Adjust the API endpoint as needed
                const data = await response.json();
                setProjects(data);
            } catch (error) {
                console.error('Error fetching projects:', error);
            }
        };

        fetchProjects();
    }, []);

    return (
        <div className="projects-container">
            <h2>Projects</h2>
            <ul className="projects-list">
                {projects.map((project) => (
                    <li key={project.id} className="project-item">
                        <h3>{project.name}</h3>
                        <p>{project.description}</p>
                        <span>Status: {project.status}</span>
                    </li>
                ))}
            </ul>
        </div>
    );
};

export default Projects;