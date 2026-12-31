import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import api from '../services/api';

export function PortfolioSettings() {
  const [token, setToken] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => { api.get('/portfolio/link').then((r) => setToken(r.data.token)).catch(() => setError('Could not load portfolio settings.')); }, []);
  const change = async (method) => { try { const r = await api({ method, url: '/portfolio/link' }); setToken(r.data.token); setError(''); } catch { setError('Could not update your portfolio link.'); } };
  return <div className="glass-card p-6 space-y-4"><h1 className="text-2xl font-bold text-white">Share your portfolio</h1><p className="text-dark-300">Your public portfolio includes your name, bio, location, education, skills, projects and profile links. Anyone with the link can view it.</p>{token ? <><a className="text-primary-400 break-all" href={`/portfolio/${token}`}>{`${window.location.origin}/portfolio/${token}`}</a><div><button className="btn-secondary" onClick={() => change('delete')}>Disable public link</button></div></> : <button className="btn-primary" onClick={() => change('post')}>Create public link</button>}{error && <p role="alert" className="text-red-400">{error}</p>}</div>;
}

export function PublicPortfolio() {
  const { token } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => { api.get(`/portfolio/public/${token}`).then((r) => setData(r.data)).catch(() => setError('This portfolio is unavailable.')); }, [token]);
  const safeLink = (url) => { try { const parsed = new URL(url); return ['http:', 'https:'].includes(parsed.protocol) ? parsed.href : null; } catch { return null; } };
  return <main className="min-h-screen bg-dark-950 text-white p-8"><div className="max-w-3xl mx-auto space-y-6">{error || (!data ? 'Loading portfolio…' : <><h1 className="text-3xl font-bold">{data.name}</h1><p>{data.bio}</p><p className="text-dark-300">{[data.location, data.degree, data.university].filter(Boolean).join(' · ')}</p><div className="flex gap-4">{[['LinkedIn', data.linkedin_url], ['GitHub', data.github_url]].map(([label, url]) => safeLink(url) && <a className="text-primary-400" key={label} href={safeLink(url)} target="_blank" rel="noreferrer">{label}</a>)}</div><h2 className="text-xl font-bold">Skills</h2><p>{data.skills.join(', ') || 'No skills added yet.'}</p><h2 className="text-xl font-bold">Projects</h2>{data.projects.map((project) => <article className="glass-card p-4" key={project.id}><h3 className="font-bold">{project.title}</h3><p>{project.description}</p><p className="text-dark-400">{project.technologies}</p>{safeLink(project.url) && <a className="text-primary-400" href={safeLink(project.url)} target="_blank" rel="noreferrer">View project</a>}</article>)}<button className="btn-secondary" onClick={() => window.print()}>Print or save as PDF</button></>)}</div></main>;
}
