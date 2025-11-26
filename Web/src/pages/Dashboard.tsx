import React, { useState } from 'react';
import MainLayout from '../layouts/MainLayout';
import NoteCard from '../components/NoteCard';
import WriteNoteCollapse from '../components/WriteNoteCollapse';
import type { Note } from '../types';

const Dashboard: React.FC = () => {
    const [activeTab, setActiveTab] = useState<'all' | 'shared' | 'pinned' | 'favorite'>('all');
    const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
    // Sample Notes Data
    const [notes] = useState<Note[]>([
        {
            id: '1',
            title: 'Weekly Planner',
            description: 'Virtual Digital Marketing Course every week on Monday, Wednesday and Saturday.',
            type: 'info',
            icon: 'calendar',
            shared: true,
            shareCount: 3,
            date: '12 Jan 2021',
        },
        {
            id: '2',
            title: 'Birthday Celebration',
            description: 'You can easily share via message, WhatsApp, emails etc.',
            type: 'purple',
            icon: 'cake',
            shared: false,
            date: '10 Jan 2021',
            isPinned: true,
        },
        {
            id: '3',
            title: 'Essay Outline',
            description: '',
            type: 'warning',
            icon: 'adjustments',
            shared: false,
            date: '09 Jan 2021',
            isFavorite: true,
            tasks: [
                { id: 't1', text: 'Content should be of topic.', completed: false },
                { id: 't2', text: '300 Words only.', completed: false },
                { id: 't3', text: 'Make presentation.', completed: false },
            ],
        },
        {
            id: '4',
            title: 'Holiday Images',
            description: '',
            type: 'success',
            icon: 'image',
            shared: false,
            date: '08 Jan 2021',
            images: ['/assets/images/page-img/43.jpg', '/assets/images/page-img/44.jpg'],
        },
        {
            id: '5',
            title: 'Event Note',
            description: 'Virtual Digital Marketing Course every week.',
            type: 'danger',
            icon: 'event',
            shared: true,
            shareCount: 2,
            date: '07 Jan 2021',
        },
    ]);

    const handleView = (id: string) => console.log('View:', id);
    const handleEdit = (id: string) => console.log('Edit:', id);
    const handleDelete = (id: string) => console.log('Delete:', id);
    const handlePin = (id: string) => console.log('Pin:', id);
    const handleFavorite = (id: string) => console.log('Favorite:', id);

    const filterNotes = () => {
        switch (activeTab) {
            case 'shared':
                return notes.filter((note) => note.shared);
            case 'pinned':
                return notes.filter((note) => note.isPinned);
            case 'favorite':
                return notes.filter((note) => note.isFavorite);
            default:
                return notes;
        }
    };

    const filteredNotes = filterNotes();

    return (
        <MainLayout>
            {/* Desktop Header */}
            <div className="desktop-header">
                <div className="card card-block topnav-left">
                    <div className="card-body write-card">
                        <div className="d-flex align-items-center justify-content-between">
                            <div className="iq-note-callapse-menu">
                                <a
                                    className="iq-note-callapse-btn show-note-button"
                                    data-toggle="collapse"
                                    href="#collapseMenu"
                                    role="button"
                                    aria-expanded="false"
                                >
                                    <i className="las la-pencil-alt pr-2"></i>Write Your Note
                                </a>
                            </div>
                        </div>
                    </div>
                </div>
                <div className="card topnav-right">
                    <div className="card-body card-content-right">
                        <ul className="list-inline m-0 p-0 d-flex align-items-center justify-content-around">
                            <li className="nav-item nav-icon dropdown">
                                <a href="#" className="search-toggle dropdown-toggle nav-icon-1">
                                    <i>
                                        <svg width="20" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                                        </svg>
                                    </i>
                                    <span className="badge badge-primary count-mail mail rounded-circle">2</span>
                                </a>
                            </li>
                            <li className="nav-item nav-icon dropdown pl-3">
                                <a href="#" className="search-toggle dropdown-toggle nav-icon-1">
                                    <i>
                                        <svg width="20" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
                                        </svg>
                                    </i>
                                    <span className="badge badge-primary count-mail rounded-circle">2</span>
                                </a>
                            </li>
                        </ul>
                    </div>
                </div>
            </div>

            {/* Notes Section */}
            <div className="row">
                <div className="col-md-12">
                    <WriteNoteCollapse />
                </div>
                {/* Main Notes List */}
                <div className="col-lg-12">
                    <div className="card card-block card-stretch">
                        <div className="card-body custom-notes-space">
                            <h3>Your Notes</h3>
                            <div className="iq-tab-content">
                                <div className="d-flex flex-wrap align-items-top justify-content-between">
                                    <ul className="d-flex nav nav-pills text-center note-tab mb-3">
                                        <li className="nav-item">
                                            <a
                                                className={`nav-link home ${activeTab === 'all' ? 'active show' : ''}`}
                                                href="#"
                                                onClick={(e) => { e.preventDefault(); setActiveTab('all'); }}
                                            >
                                                All
                                            </a>
                                        </li>
                                        <li className="nav-item">
                                            <a
                                                className={`nav-link home ${activeTab === 'shared' ? 'active show' : ''}`}
                                                href="#"
                                                onClick={(e) => { e.preventDefault(); setActiveTab('shared'); }}
                                            >
                                                Shared Notes
                                            </a>
                                        </li>
                                        <li className="nav-item">
                                            <a
                                                className={`nav-link home ${activeTab === 'pinned' ? 'active show' : ''}`}
                                                href="#"
                                                onClick={(e) => { e.preventDefault(); setActiveTab('pinned'); }}
                                            >
                                                Pin Notes
                                            </a>
                                        </li>
                                        <li className="nav-item">
                                            <a
                                                className={`nav-link home ${activeTab === 'favorite' ? 'active show' : ''}`}
                                                href="#"
                                                onClick={(e) => { e.preventDefault(); setActiveTab('favorite'); }}
                                            >
                                                Favourite Notes
                                            </a>
                                        </li>
                                    </ul>

                                    <div className="media align-items-top iq-grid">
                                        <div className="view-btn rounded body-bg btn-dropdown filter-btn mr-3">
                                            <div className="dropdown">
                                                <span className="dropdown-toggle cursor-pointer">
                                                    <i className="las la-filter font-size-20"></i>
                                                </span>
                                            </div>
                                        </div>
                                        <div className="list-grid-toggle cursor-pointer">
                                            <span
                                                className={`icon i-grid rounded ${viewMode === 'grid' ? 'active' : ''}`}
                                                onClick={() => setViewMode('grid')}
                                            >
                                                <i className="ri-layout-grid-line font-size-20"></i>
                                            </span>
                                            <span
                                                className={`icon i-list rounded ${viewMode === 'list' ? 'active' : ''}`}
                                                onClick={() => setViewMode('list')}
                                            >
                                                <i className="ri-list-check font-size-20"></i>
                                            </span>
                                            <span className="label label-list">List</span>
                                        </div>
                                    </div>
                                </div>

                                {/* Notes Grid/List */}
                                <div className="note-content tab-content">
                                    <div className={`icon active animate__animated animate__fadeIn i-${viewMode}`}>
                                        <div className="row">
                                            {filteredNotes.map((note) => (
                                                <div key={note.id} className="col-lg-4 col-md-6 mb-4">
                                                    <NoteCard
                                                        note={note}
                                                        onView={handleView}
                                                        onEdit={handleEdit}
                                                        onDelete={handleDelete}
                                                        onPin={handlePin}
                                                        onFavorite={handleFavorite}
                                                    />
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </MainLayout>
    );
};

export default Dashboard;