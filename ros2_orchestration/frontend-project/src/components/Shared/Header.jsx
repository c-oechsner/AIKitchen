import React from 'react';

export const Header = ({ title, navLinks }) => {
  return (
    <header className="bg-green-700 text-white p-4">
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-bold">{title}</h1>
        {navLinks && (
          <nav className="flex space-x-4">
            {navLinks.map((link, index) => (
              <a
                key={index}
                href={link.href}
                className="bg-white text-green-700 px-4 py-2 rounded hover:bg-green-600 hover:text-white transition duration-300"
              >
                {link.label}
              </a>
            ))}
          </nav>
        )}
      </div>
    </header>
  );
};
